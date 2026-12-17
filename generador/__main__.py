"""Genera los datos ficticios de La Luna, siembra los errores del catálogo y los carga en las tres fuentes.

Uso dentro del contenedor:  python -m generador [--semilla N] [--beneficiarios N] [--evidencia carpeta]
"""
import json
import time
from collections import Counter

from . import VERSION, cargar, formatos, parametros, referencia, verificar
from .entidades import Mundo
from .errores import CATALOGO, TASAS, Sembrador


def main() -> int:
    p = parametros.leer()
    inicio = time.perf_counter()

    mundo = Mundo(p).construir()
    ref_pg, ref_mongo, ref_csv = formatos.postgres(mundo), formatos.mongo(mundo), formatos.csv(mundo)
    sembrador = Sembrador(p.semilla, p.fecha_corte)
    pg, mongo, csv = sembrador.postgres(ref_pg), sembrador.mongo(ref_mongo), sembrador.csv(ref_csv)

    cargar.postgres(pg)
    cargar.mongo(mongo)
    filas_csv = cargar.archivos_csv(csv)
    referencia.guardar(p.salida / "referencia", referencia.filas_referencia(ref_pg, ref_mongo, ref_csv),
                       sembrador.registro, filas_csv, mundo.externos)

    tamanos = {("postgres", t): len(f) for t, f in ref_pg.items()}
    tamanos |= {("mongo", c): len(d) for c, d in ref_mongo.items()}
    tamanos |= {("csv", a): len(f) for a, f in ref_csv.items()}
    reglas = verificar.verificar(mundo, sembrador.registro, tamanos)

    cargados = {f"postgres.{t}": len(f) for t, f in pg.items()}
    cargados |= {f"mongo.{c}": len(d) for c, d in mongo.items()}
    cargados |= {f"csv.{a}": len(f) for a, f in csv.items()}
    sembrados = Counter((s["error"], s["fuente"], s["objeto"]) for s in sembrador.registro if s["registro"])
    resumen = {
        "version_generador": VERSION,
        "conjunto": p.conjunto,
        "parametros": {"semilla": p.semilla, "beneficiarios": p.beneficiarios, "fecha_corte": str(p.fecha_corte)},
        "huella_sha256_fuentes": referencia.huella(pg, mongo, csv),
        "registros_cargados": cargados,
        "registros_referencia": {f"{f}.{o}": n for (f, o), n in tamanos.items()},
        "catalogo": {k: {"descripcion": d, "dimension": dim, "tasas": TASAS.get(k, "estructural")}
                     for k, (d, dim) in CATALOGO.items()},
        "errores_sembrados": [dict(error=e, fuente=f, objeto=o, registros=n)
                              for (e, f, o), n in sorted(sembrados.items())],
        "reglas_de_coherencia": reglas,
    }
    p.evidencia.mkdir(parents=True, exist_ok=True)
    (p.evidencia / "generacion.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf-8")

    print(f"Conjunto {p.conjunto} cargado en {time.perf_counter() - inicio:.1f} s")
    for nombre, n in cargados.items():
        print(f"  {nombre:<40} {n:>6}")
    fallidas = [r for r in reglas if not r["cumple"]]
    print(f"Reglas de coherencia: {len(reglas) - len(fallidas)} de {len(reglas)} cumplen")
    for r in fallidas:
        print(f"  NO CUMPLE: {r['regla']} ({r['fallas']} de {r['revisados']}) {r['detalle']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
