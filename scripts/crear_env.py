"""Crea el archivo .env a partir de .env.example con claves aleatorias.

No reemplaza un .env existente: si ya tienes uno, tus bases usan esas claves.
"""
import secrets
from pathlib import Path

CLAVES = {"PG_CLAVE", "PG_CLAVE_LECTOR", "MONGO_CLAVE", "MONGO_CLAVE_LECTOR", "DUCKDB_CLAVE", "SAL_SEUDONIMO"}

raiz = Path(__file__).resolve().parent.parent
destino = raiz / ".env"

if destino.exists():
    print(".env ya existe; no se modificó.")
    raise SystemExit(0)

lineas = []
for linea in (raiz / ".env.example").read_text(encoding="utf-8").splitlines():
    nombre, separador, valor = linea.partition("=")
    if separador and nombre in CLAVES and not valor:
        linea = f"{nombre}={secrets.token_hex(16)}"
    lineas.append(linea)

destino.write_text("\n".join(lineas) + "\n", encoding="utf-8")
print(".env creado con claves nuevas. Guárdalo solo en tu equipo.")
