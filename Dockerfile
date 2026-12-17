# syntax=docker/dockerfile:1
FROM python:3.12.16-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DBT_SEND_ANONYMOUS_USAGE_STATS=false

WORKDIR /app

# dbt necesita git para "dbt deps" y lo exige en "dbt debug".
RUN apt-get update \
 && apt-get install -y --no-install-recommends git \
 && rm -rf /var/lib/apt/lists/*

RUN --mount=type=cache,target=/root/.cache/pip \
    --mount=type=bind,source=requirements.txt,target=/tmp/requirements.txt \
    pip install -r /tmp/requirements.txt

# Usuario sin privilegios. UID 1000 coincide con el usuario habitual en Linux,
# así los archivos que el contenedor escribe en carpetas compartidas no quedan de root.
RUN useradd --create-home --uid 1000 equipo \
 && mkdir -p /almacen /datos/csv /app/salidas /app/docs/diagnostico \
 && chown -R equipo:equipo /almacen /datos /app

USER equipo

# La extensión postgres de DuckDB se descarga al construir la imagen, no en cada ejecución.
RUN python -c "import duckdb; duckdb.sql('INSTALL postgres')"

COPY --chown=equipo:equipo . .

ENTRYPOINT ["bash", "scripts/ejecutar.sh"]
CMD ["fase1"]
