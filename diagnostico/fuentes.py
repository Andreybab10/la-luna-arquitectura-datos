"""Lee las tres fuentes sin modificarlas y las deja como tablas en una base DuckDB en memoria.

PostgreSQL y MongoDB se leen con el usuario lector, que solo tiene permiso de consulta.
Esta lectura sirve para el perfilado; no es la carga a Bronze, que llega en el hito H3.
"""
import csv
import json
import os
from collections import Counter
from pathlib import Path

import duckdb
import pandas as pd
from pymongo import MongoClient

TABLAS_PG = ["programas", "promotores", "hogares", "beneficiarios", "inscripciones"]
COLECCIONES = ["visitas_domiciliarias", "tamizajes_salud"]


def canonico(registro: dict) -> str:
    return json.dumps(registro, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def rutas(doc: dict, prefijo: str = ""):
    for clave, valor in doc.items():
        if isinstance(valor, dict):
            yield from rutas(valor, f"{prefijo}{clave}.")
        else:
            yield f"{prefijo}{clave}"


def _registrar(con: duckdb.DuckDBPyConnection, nombre: str, df: pd.DataFrame, select: str = "*"):
    con.register("t", df)
    con.execute(f"CREATE OR REPLACE TABLE {nombre} AS SELECT {select} FROM t")
    con.unregister("t")


def leer_postgres(con) -> list[tuple]:
    con.execute("LOAD postgres")
    dsn = (f"host={os.environ.get('PG_HOST', 'postgres')} port=5432 dbname=inscripcion "
           f"user=lector password={os.environ['PG_CLAVE_LECTOR']}")
    con.execute(f"ATTACH '{dsn}' AS pg (TYPE postgres, READ_ONLY)")
    for tabla in TABLAS_PG:
        con.execute(f"CREATE TABLE pg_{tabla} AS SELECT * FROM pg.public.{tabla}")
    columnas = con.execute("""
        SELECT table_name, column_name, data_type FROM duckdb_columns()
        WHERE database_name = 'pg' AND schema_name = 'public' ORDER BY table_name, column_index""").fetchall()
    con.execute("DETACH pg")
    return columnas


def leer_mongo(con) -> dict[str, Counter]:
    uri = (f"mongodb://lector:{os.environ['MONGO_CLAVE_LECTOR']}@{os.environ.get('MONGO_HOST', 'mongo')}:27017/"
           "la_luna_campo?authSource=la_luna_campo")
    presentes = {}
    with MongoClient(uri) as cliente:
        base = cliente["la_luna_campo"]
        for coleccion in COLECCIONES:
            docs = list(base[coleccion].find())
            presentes[coleccion] = Counter((d.get("version"), r) for d in docs for r in rutas(d))
            df = pd.DataFrame({"orden": range(1, len(docs) + 1), "_id": [str(d["_id"]) for d in docs],
                               "doc": [canonico(d) for d in docs]})
            _registrar(con, f"mongo_{coleccion}", df, "orden, _id, doc::JSON AS doc")
    return presentes


def leer_csv(con, carpeta: Path) -> dict:
    """Cada archivo se lee con el separador que detecta DuckDB y se numeran sus filas."""
    info = {}
    for ruta in sorted(carpeta.glob("asistencia_*.csv")):
        detectado = con.execute("SELECT Delimiter, HasHeader, Columns FROM sniff_csv(?)", [str(ruta)]).fetchall()[0]
        crudo = ruta.read_bytes()
        with open(ruta, encoding="utf-8-sig", newline="") as archivo:
            filas = list(csv.reader(archivo, delimiter=detectado[0]))
        encabezado, datos = filas[0], filas[1:]
        df = pd.DataFrame(datos, columns=encabezado)
        df.insert(0, "fila", range(1, len(datos) + 1))
        df.insert(0, "archivo", ruta.name)
        sede = ruta.stem.removeprefix("asistencia_")
        _registrar(con, f"csv_{sede}", df)
        info[ruta.name] = {
            "separador_detectado": detectado[0],
            "encabezado_detectado": bool(detectado[1]),
            "columnas_detectadas_por_duckdb": [c["name"] for c in detectado[2]],
            "columnas": encabezado,
            "filas": len(datos),
            "marca_bom_utf8": crudo.startswith(b"\xef\xbb\xbf"),
            "fin_de_linea": "CRLF (Windows)" if b"\r\n" in crudo[:4096] else "LF",
        }
    patron = str(carpeta / "asistencia_*.csv")
    try:
        consulta = (f"FROM read_csv('{patron}', all_varchar = true, union_by_name = true, filename = true)")
        columnas = [c[0] for c in con.execute(f"DESCRIBE SELECT * {consulta}").fetchall()]
        filas = con.execute(f"SELECT count(*) {consulta}").fetchall()[0][0]
        info["lectura_conjunta_guia_dbt"] = {"resultado": "se pudo leer", "filas": filas, "columnas": columnas}
    except duckdb.Error as error:
        info["lectura_conjunta_guia_dbt"] = {"resultado": "error", "mensaje": str(error).splitlines()[0]}
    return info
