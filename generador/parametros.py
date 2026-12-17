import argparse
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Parametros:
    semilla: int
    beneficiarios: int
    fecha_corte: date
    salida: Path
    evidencia: Path

    @property
    def conjunto(self) -> str:
        """Nombre del conjunto sintético: con los mismos parámetros se obtienen los mismos datos."""
        return f"s{self.semilla}-n{self.beneficiarios}-c{self.fecha_corte:%Y%m%d}"


def leer() -> Parametros:
    lector = argparse.ArgumentParser(prog="python -m generador", description="Genera las fuentes simuladas de La Luna.")
    lector.add_argument("--semilla", type=int, default=int(os.environ.get("SEMILLA", "20261130")))
    lector.add_argument("--beneficiarios", type=int, default=int(os.environ.get("BENEFICIARIOS", "1200")))
    lector.add_argument("--fecha-corte", default=os.environ.get("FECHA_CORTE", "2026-11-30"))
    lector.add_argument("--salida", default="salidas", help="carpeta para la copia de referencia y el registro de errores")
    lector.add_argument("--evidencia", default="docs/diagnostico", help="carpeta para el resumen sin datos personales")
    a = lector.parse_args()
    if not 50 <= a.beneficiarios <= 50_000:
        lector.error("--beneficiarios debe estar entre 50 y 50.000")
    return Parametros(a.semilla, a.beneficiarios, date.fromisoformat(a.fecha_corte), Path(a.salida), Path(a.evidencia))
