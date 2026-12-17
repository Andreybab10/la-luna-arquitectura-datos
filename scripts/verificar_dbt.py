"""Comprueba el proyecto dbt inicial (semana 4) y deja la evidencia en docs/diagnostico/verificacion_dbt.json.

1. La macro seudonimizar da el mismo código a un documento escrito con y sin puntos, y códigos distintos
   a documentos distintos.
2. privado.duckdb está cifrado: no abre sin la clave y sí abre con ella.
3. gold.duckdb abre sin clave: es el archivo que se puede entregar.
"""
import json
import os
from pathlib import Path

import duckdb
from dbt.cli.main import dbtRunner

PROYECTO = Path("/app/dbt_la_luna")
PRIVADO, GOLD = Path("/almacen/privado.duckdb"), Path("/almacen/gold.duckdb")
EVIDENCIA = Path("/app/docs/diagnostico/verificacion_dbt.json")


def macro_seudonimizar() -> dict:
    consulta = ("select {{ seudonimizar(\"'1.023.456'\") }} = {{ seudonimizar(\"'1023456'\") }} as mismo_codigo, "
                "{{ seudonimizar(\"'1023456'\") }} <> {{ seudonimizar(\"'1023457'\") }} as codigos_distintos, "
                "length({{ seudonimizar(\"'1023456'\") }}) as longitud")
    resultado = dbtRunner().invoke(["show", "--inline", consulta, "--project-dir", str(PROYECTO),
                                    "--profiles-dir", str(PROYECTO), "--quiet"])
    if not resultado.success:
        raise SystemExit(f"dbt show falló: {resultado.exception}")
    fila = resultado.result.results[0].agate_table.rows[0]
    return {"mismo_codigo_con_y_sin_puntos": bool(fila[0]), "codigos_distintos_para_documentos_distintos": bool(fila[1]),
            "longitud_del_codigo": int(fila[2])}


def abre(ruta: Path, clave: str | None) -> bool:
    con = duckdb.connect()
    opciones = f" (ENCRYPTION_KEY '{clave}', READ_ONLY)" if clave else " (READ_ONLY)"
    try:
        con.execute(f"ATTACH '{ruta}' AS prueba{opciones}")
        return True
    except duckdb.Error:
        return False
    finally:
        con.close()


def main() -> int:
    # Los archivos se prueban antes de invocar dbt: dbt deja la base abierta dentro de este mismo proceso.
    archivos = {
        "privado_existe": PRIVADO.exists(),
        "privado_abre_sin_clave": abre(PRIVADO, None),
        "privado_abre_con_clave": abre(PRIVADO, os.environ["DUCKDB_CLAVE"]),
        "gold_existe": GOLD.exists(),
        "gold_abre_sin_clave": abre(GOLD, None),
    }
    macro = macro_seudonimizar()
    cumple = (all(macro[k] for k in ("mismo_codigo_con_y_sin_puntos", "codigos_distintos_para_documentos_distintos"))
              and archivos["privado_existe"] and not archivos["privado_abre_sin_clave"]
              and archivos["privado_abre_con_clave"] and archivos["gold_abre_sin_clave"])
    evidencia = {"macro_seudonimizar": macro, "archivos_duckdb": archivos, "cumple": cumple}
    EVIDENCIA.write_text(json.dumps(evidencia, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for grupo, valores in evidencia.items():
        print(f"{grupo}: {valores}")
    return 0 if cumple else 1


if __name__ == "__main__":
    raise SystemExit(main())
