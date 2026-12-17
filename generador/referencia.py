"""Guarda la copia de referencia y el registro de errores sembrados.

Estos archivos tienen datos ficticios a nivel de persona: quedan en salidas/, que no se sube a Git.
"""
import hashlib
import json
from pathlib import Path

import duckdb
import pandas as pd


def canonico(registro: dict) -> str:
    return json.dumps(registro, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def _sin_ocultos(registro: dict) -> dict:
    return {k: v for k, v in registro.items() if k != "_uid"}


def filas_referencia(pg: dict, mongo: dict, csv: dict) -> list[tuple[str, str, str, str]]:
    filas = []
    claves = {"programas": "programa_id", "promotores": "promotor_id", "hogares": "hogar_id",
              "beneficiarios": "beneficiario_id", "inscripciones": "inscripcion_id"}
    for tabla, registros in pg.items():
        filas += [("postgres", tabla, f"{tabla}:{r[claves[tabla]]}", canonico(r)) for r in registros]
    for coleccion, docs in mongo.items():
        filas += [("mongo", coleccion, d["_id"], canonico(d)) for d in docs]
    for archivo, registros in csv.items():
        filas += [("csv", archivo, r["_uid"], canonico(_sin_ocultos(r))) for r in registros]
    return filas


def huella(pg: dict, mongo: dict, csv: dict) -> str:
    """SHA-256 de lo que quedó cargado en las fuentes. Misma semilla y parámetros: misma huella."""
    h = hashlib.sha256()
    for fuente, objeto, clave, registro in filas_referencia(pg, mongo, csv):
        h.update(f"{fuente}|{objeto}|{clave}|{registro}\n".encode())
    return h.hexdigest()


def guardar(carpeta: Path, referencia: list, errores: list[dict], filas_csv: list, externos: list[dict]) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    for viejo in carpeta.glob("*.parquet"):
        viejo.unlink()
    con = duckdb.connect()
    tablas = {
        "referencia": pd.DataFrame(referencia, columns=["fuente", "objeto", "clave", "registro"]),
        "errores_sembrados": pd.DataFrame(errores, columns=["fuente", "objeto", "registro", "campo", "error",
                                                            "antes", "despues"]),
        "csv_filas": pd.DataFrame(filas_csv, columns=["archivo", "fila", "uid"]),
        "asistentes_externos": pd.DataFrame(externos, columns=["documento", "nombre"]),
    }
    for nombre, df in tablas.items():
        con.register("t", df)
        con.execute(f"COPY t TO '{carpeta / (nombre + '.parquet')}' (FORMAT parquet)")
        con.unregister("t")
    con.close()
