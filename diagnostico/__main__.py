"""Diagnóstico de las fuentes (Fase 1, pasos 6 a 8): perfilado, línea base de calidad y clasificación.

Uso dentro del contenedor:  python -m diagnostico [--referencia carpeta] [--evidencia carpeta]
Todo lo que se escribe en la carpeta de evidencia es agregado: no contiene datos de personas.
"""
import argparse
import csv
import hashlib
import json
import os
import platform
import time
from pathlib import Path

import duckdb

from . import fichas, fuentes, graficos, hallazgos, perfil

RAIZ = Path(__file__).resolve().parent


def escribir_csv(ruta: Path, filas: list[dict]) -> None:
    with open(ruta, "w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(filas[0]), lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)


def escribir_json(ruta: Path, datos) -> None:
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    lector = argparse.ArgumentParser(prog="python -m diagnostico")
    lector.add_argument("--referencia", default="salidas/referencia")
    lector.add_argument("--evidencia", default="docs/diagnostico")
    lector.add_argument("--fecha-corte", default=os.environ.get("FECHA_CORTE", "2026-11-30"))
    a = lector.parse_args()
    referencia, evidencia, corte = Path(a.referencia), Path(a.evidencia), a.fecha_corte
    evidencia.mkdir(parents=True, exist_ok=True)
    inicio = time.perf_counter()

    con = duckdb.connect()
    columnas_pg = fuentes.leer_postgres(con)
    rutas_mongo = fuentes.leer_mongo(con)
    info_csv = fuentes.leer_csv(con, Path(os.environ.get("DATOS_CSV", "/datos/csv")))
    perfil.preparar(con)

    clasificacion = perfil.leer_clasificacion(RAIZ / "clasificacion_campos.csv")
    sin_clasificar = perfil.campos_sin_clasificar(columnas_pg, rutas_mongo, info_csv, clasificacion)
    inventario = perfil.inventario(con, clasificacion)
    linea_base, validez_por_campo = perfil.linea_base(con, clasificacion, corte, referencia)
    formatos = [dict(zip(("conjunto", "variante", "formato", "registros"), f)) for f in con.execute(
        "SELECT conjunto, variante, formato, registros FROM formatos ORDER BY conjunto, variante, formato").fetchall()]
    deteccion = hallazgos.deteccion(con, referencia)
    correspondencia = hallazgos.correspondencia(con, referencia)
    negocio = hallazgos.indicadores_negocio(con, referencia, corte)
    privacidad = hallazgos.privacidad(con)
    privacidad["falsas_marcas_de_nombre"] = hallazgos.explicar_falsos_e2(con)

    escribir_csv(evidencia / "inventario_campos.csv", inventario)
    escribir_csv(evidencia / "linea_base.csv", linea_base)
    escribir_csv(evidencia / "validez_por_campo.csv", validez_por_campo)
    escribir_csv(evidencia / "formatos_fecha.csv", formatos)
    escribir_csv(evidencia / "deteccion_errores.csv", deteccion)
    escribir_csv(evidencia / "correspondencia.csv", correspondencia)
    escribir_json(evidencia / "lectura_csv.json", info_csv)
    escribir_json(evidencia / "indicadores_negocio.json", negocio)
    escribir_json(evidencia / "privacidad.json", privacidad)

    generacion_ruta = evidencia / "generacion.json"
    generacion = json.loads(generacion_ruta.read_text(encoding="utf-8")) if generacion_ruta.exists() else {}
    niveles = {}
    for fila in clasificacion:
        niveles[fila["clasificacion"]] = niveles.get(fila["clasificacion"], 0) + 1
    periodos = {c: (str(a), str(b), m) for c, a, b, m in con.execute("""
        SELECT conjunto, min(fecha_d), max(fecha_d), count(DISTINCT date_trunc('month', fecha_d))
        FROM eventos GROUP BY conjunto""").fetchall()}
    periodos["Beneficiarios"] = tuple(str(x) for x in con.execute(
        "SELECT min(fecha_registro), max(fecha_registro) FROM pg_beneficiarios").fetchall()[0])
    graficos.generar(evidencia / "graficos", linea_base, deteccion, formatos)
    fichas.escribir(evidencia / "fichas_tecnicas.md", generacion, inventario, linea_base, formatos, info_csv,
                    correspondencia, privacidad, corte, periodos)

    archivos = sorted(p for p in evidencia.rglob("*") if p.is_file() and p.name != "diagnostico.json")
    resumen = {
        "conjunto": generacion.get("conjunto"),
        "fecha_corte": corte,
        "versiones": {"python": platform.python_version(), "duckdb": duckdb.__version__},
        "criterios_h2": {
            "fichas_tecnicas": (evidencia / "fichas_tecnicas.md").exists(),
            "informe_de_perfilado": (evidencia / "inventario_campos.csv").exists(),
            "campos_observados_sin_clasificar": sin_clasificar,
            "campos_clasificados_por_nivel": dict(sorted(niveles.items())),
        },
        "huellas_sha256": {str(p.relative_to(evidencia)): hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in archivos},
    }
    escribir_json(evidencia / "diagnostico.json", resumen)

    print(f"Diagnóstico escrito en {evidencia} en {time.perf_counter() - inicio:.1f} s")
    print(f"{'Indicador':<14}" + "".join(f"{c:>15}" for c in perfil.CONJUNTOS) + f"{'Meta':>8}")
    for indicador in perfil.METAS:
        valores = {f["conjunto"]: f["valor"] for f in linea_base if f["indicador"] == indicador}
        print(f"{indicador:<14}" + "".join(f"{valores[c]:>14.1f}%" for c in perfil.CONJUNTOS)
              + f"{perfil.METAS[indicador]:>7.0f}%")
    print(f"Campos observados sin clasificar: {len(sin_clasificar)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
