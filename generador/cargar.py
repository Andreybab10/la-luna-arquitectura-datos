"""Escribe los registros en las tres fuentes simuladas. Cada carga reemplaza la anterior."""
import csv
import os
from pathlib import Path

import psycopg
from pymongo import MongoClient

from .formatos import ENCABEZADOS

RAIZ = Path(__file__).resolve().parent.parent
ORDEN_TABLAS = ["programas", "promotores", "hogares", "beneficiarios", "inscripciones"]


def postgres(tablas: dict[str, list[dict]]) -> None:
    dsn = (f"host={os.environ.get('PG_HOST', 'postgres')} port=5432 dbname=inscripcion "
           f"user=fundacion password={os.environ['PG_CLAVE']}")
    with psycopg.connect(dsn) as con:
        con.execute((RAIZ / "fuentes" / "postgres" / "esquema.sql").read_text(encoding="utf-8"))
        for tabla in ORDEN_TABLAS:
            filas = tablas[tabla]
            columnas = list(filas[0])
            with con.cursor().copy(f"COPY {tabla} ({', '.join(columnas)}) FROM STDIN") as copia:
                for fila in filas:
                    copia.write_row([fila[c] for c in columnas])


def mongo(colecciones: dict[str, list[dict]]) -> None:
    uri = (f"mongodb://fundacion:{os.environ['MONGO_CLAVE']}@{os.environ.get('MONGO_HOST', 'mongo')}:27017/"
           "?authSource=admin")
    with MongoClient(uri) as cliente:
        base = cliente["la_luna_campo"]
        for nombre, docs in colecciones.items():
            base.drop_collection(nombre)
            base[nombre].insert_many([dict(d) for d in docs], ordered=True)


def archivos_csv(archivos: dict[str, list[dict]]) -> list[tuple[str, int, str]]:
    """La sede Norte exporta desde Google Sheets (coma, UTF-8); la Sur desde Excel (punto y coma, BOM, CRLF).

    Devuelve qué registro quedó en cada fila de datos, para comparar después con la referencia.
    """
    carpeta = Path(os.environ.get("DATOS_CSV", "/datos/csv"))
    carpeta.mkdir(parents=True, exist_ok=True)
    for viejo in carpeta.glob("asistencia_*.csv"):
        viejo.unlink()
    filas_por_registro = []
    for nombre, filas in archivos.items():
        norte = nombre == "asistencia_norte.csv"
        encabezado = ENCABEZADOS[nombre]
        with open(carpeta / nombre, "w", encoding="utf-8" if norte else "utf-8-sig", newline="") as archivo:
            escritor = csv.writer(archivo, delimiter="," if norte else ";", lineterminator="\n" if norte else "\r\n")
            escritor.writerow(encabezado)
            for numero, fila in enumerate(filas, start=1):
                escritor.writerow([fila[c] for c in encabezado])
                filas_por_registro.append((nombre, numero, fila["_uid"]))
    return filas_por_registro
