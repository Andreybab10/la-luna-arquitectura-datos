#!/usr/bin/env bash
# Punto de entrada del contenedor pipeline.
#   fase1          genera y carga las fuentes, hace el diagnóstico y verifica dbt (por defecto)
#   generar        solo genera los datos ficticios y los carga en las tres fuentes
#   diagnosticar   solo perfila las fuentes y escribe la evidencia en docs/diagnostico
#   verificar-dbt  comprueba la conexión de dbt, el cifrado y la macro de seudonimización
#   cualquier otro comando se ejecuta tal cual (por ejemplo: dbt debug, bash)
set -euo pipefail

verificar_dbt() {
  # dbt debug imprime las opciones del ATTACH, incluida la clave de cifrado: se enmascara antes de mostrarla.
  dbt debug --project-dir /app/dbt_la_luna --profiles-dir /app/dbt_la_luna \
    | sed -E "s/('encryption_key': ')[^']*'/\1********'/"
  python /app/scripts/verificar_dbt.py
}

case "${1:-fase1}" in
  fase1)
    python -m generador
    python -m diagnostico
    verificar_dbt
    ;;
  generar)       shift; python -m generador "$@" ;;
  diagnosticar)  shift; python -m diagnostico "$@" ;;
  verificar-dbt) verificar_dbt ;;
  *)             exec "$@" ;;
esac
