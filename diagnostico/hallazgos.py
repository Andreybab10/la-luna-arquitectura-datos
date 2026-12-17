"""Hallazgos del diagnóstico que van más allá de los seis indicadores.

1. Detección: qué parte de los errores sembrados encuentran las reglas del perfilado.
2. Correspondencia: registros de campo y de talleres que no se pueden unir al sistema de inscripción.
3. Privacidad: datos personales en texto libre y registros de menores.
4. Indicadores de negocio calculados con los datos tal como están, frente a la copia de referencia.
"""
from pathlib import Path

DOC_TEXTO = "NOT vacio(documento) AND NOT regexp_full_match(documento, '[0-9]+')"

MARCAS = {
    "E1": [f"SELECT clave FROM benef WHERE {DOC_TEXTO}", f"SELECT clave FROM eventos WHERE {DOC_TEXTO}"],
    "E2": ["SELECT clave FROM eventos WHERE cruza AND NOT vacio(nombre) AND NOT vacio(nombre_pg) AND nombre <> nombre_pg"],
    "E3": ["SELECT clave FROM duplicados WHERE posicion > 1"],
    "E4": [
        "SELECT clave FROM benef WHERE vacio(documento) OR vacio(nombres) OR vacio(apellidos) "
        "OR fecha_nacimiento IS NULL OR vacio(sexo) OR vacio(telefono) OR vacio(tipo_documento)",
        "SELECT 'hogares:' || hogar_id FROM pg_hogares WHERE vacio(direccion) OR vacio(barrio) OR vacio(municipio_codigo)",
        "SELECT clave FROM eventos WHERE vacio(documento) OR vacio(nombre) OR vacio(fecha) "
        "OR (conjunto <> 'Asistencia' AND vacio(promotor)) OR (conjunto = 'Asistencia' AND vacio(taller))",
    ],
    "E5": ["SELECT clave FROM eventos WHERE formato <> 'vacía' AND formato <> formato_previsto"],
    "E8": ["SELECT clave FROM eventos WHERE conjunto = 'Visitas' AND cruza AND "
           "((NOT vacio(barrio) AND NOT vacio(barrio_pg) AND barrio <> barrio_pg) OR "
           "(NOT vacio(telefono) AND NOT vacio(telefono_pg) AND telefono <> telefono_pg))"],
    "E9": ["SELECT clave FROM benef WHERE autoriza_tratamiento IS NOT TRUE",
           "SELECT clave FROM eventos WHERE NOT afirmativo(autoriza)"],
    "E10": ["SELECT clave FROM eventos WHERE "
            "(NOT vacio(duracion) AND NOT coalesce(try_cast(duracion AS INTEGER) BETWEEN 5 AND 240, FALSE)) OR "
            "(NOT vacio(talla) AND NOT coalesce(try_cast(talla AS DOUBLE) BETWEEN 135 AND 200, FALSE)) OR "
            "(NOT vacio(peso) AND NOT coalesce(try_cast(peso AS DOUBLE) BETWEEN 30 AND 180, FALSE)) OR "
            "(NOT vacio(imc) AND NOT coalesce(try_cast(imc AS DOUBLE) BETWEEN 15 AND 50, FALSE)) OR "
            "(NOT vacio(sistolica) AND NOT coalesce(try_cast(sistolica AS INTEGER) BETWEEN 80 AND 220, FALSE)) OR "
            "(NOT vacio(diastolica) AND NOT coalesce(try_cast(diastolica AS INTEGER) BETWEEN 45 AND 130, FALSE))"],
}

REGLA = {
    "E1": "El documento tiene caracteres distintos de dígitos",
    "E2": "El nombre no coincide con el del sistema de inscripción para el mismo documento",
    "E3": "Otro registro tiene el mismo documento, fecha y promotor o taller",
    "E4": "Algún campo obligatorio (distinto de la autorización) está vacío",
    "E5": "El formato de la fecha no es el más usado en su fuente y versión",
    "E8": "El barrio o el teléfono no coincide con el sistema de inscripción",
    "E9": "La autorización es negativa, está vacía o falta",
    "E10": "El valor está fuera del rango o del dominio esperado",
}


def _conjunto(clave: str, conjuntos_eventos: dict[str, str]) -> str:
    if clave.startswith("beneficiarios:"):
        return "Beneficiarios"
    if clave.startswith("hogares:"):
        return "Hogares"
    return conjuntos_eventos.get(clave, "Asistencia" if ".csv:" in clave else "?")


def deteccion(con, carpeta_referencia: Path, marcas_extra: dict | None = None) -> list[dict]:
    con.execute(f"""
        CREATE OR REPLACE TABLE sembrados AS
        SELECT s.error, CASE WHEN s.fuente = 'csv' THEN f.archivo || ':' || f.fila ELSE s.registro END AS clave
        FROM read_parquet('{carpeta_referencia / 'errores_sembrados.parquet'}') s
        LEFT JOIN read_parquet('{carpeta_referencia / 'csv_filas.parquet'}') f ON s.fuente = 'csv' AND f.uid = s.registro
        WHERE s.registro IS NOT NULL AND NOT (s.error = 'E3' AND s.objeto = 'inscripciones')""")
    conjuntos_eventos = dict(con.execute("SELECT clave, conjunto FROM eventos").fetchall())
    reglas = dict(MARCAS, **(marcas_extra or {}))
    filas = []
    for error in sorted(set(reglas) | {e for (e,) in con.execute("SELECT DISTINCT error FROM sembrados").fetchall()},
                        key=lambda e: int(e[1:])):
        sembrados = {c for (c,) in con.execute("SELECT clave FROM sembrados WHERE error = ?", [error]).fetchall()}
        marcados = set()
        for consulta in reglas.get(error, []):
            marcados |= {c for (c,) in con.execute(consulta).fetchall()}
        por_conjunto = {}
        for clave in sembrados | marcados:
            c = _conjunto(clave, conjuntos_eventos)
            d = por_conjunto.setdefault(c, [0, 0, 0])
            d[0] += clave in sembrados
            d[1] += clave in sembrados and clave in marcados
            d[2] += clave in marcados and clave not in sembrados
        for conjunto, (n_sembrados, detectados, sin_siembra) in sorted(por_conjunto.items()):
            filas.append(dict(error=error, regla=REGLA.get(error, "Sin regla de detección"), conjunto=conjunto,
                              sembrados=n_sembrados, detectados=detectados,
                              sensibilidad=round(100 * detectados / n_sembrados, 1) if n_sembrados else None,
                              marcados_sin_siembra=sin_siembra))
    return filas


def explicar_falsos_e2(con) -> dict:
    """Marcas de nombre distinto en registros sin siembra: ¿el error estaba en el sistema de inscripción?"""
    total, explicadas = con.execute("""
        SELECT count(*), count(*) FILTER (WHERE 'beneficiarios:' || e.beneficiario_id IN
                                          (SELECT clave FROM sembrados WHERE error = 'E2'))
        FROM eventos e
        WHERE cruza AND NOT vacio(nombre) AND NOT vacio(nombre_pg) AND nombre <> nombre_pg
          AND clave NOT IN (SELECT clave FROM sembrados WHERE error = 'E2')""").fetchall()[0]
    return {"marcados_sin_siembra": total, "por_nombre_alterado_en_inscripcion": explicadas}


def correspondencia(con, carpeta_referencia: Path) -> list[dict]:
    con.execute(f"""CREATE OR REPLACE TABLE externos AS
        SELECT DISTINCT documento FROM read_parquet('{carpeta_referencia / 'asistentes_externos.parquet'}')""")
    filas = con.execute("""
        SELECT conjunto, count(*) AS registros,
               count(*) FILTER (WHERE vacio(documento)) AS sin_documento,
               count(*) FILTER (WHERE NOT vacio(documento) AND documento IN (SELECT documento FROM benef
                                                                              WHERE documento IS NOT NULL)) AS cruzan_tal_cual,
               count(*) FILTER (WHERE cruza) AS cruzan_normalizando,
               count(*) FILTER (WHERE NOT vacio(documento) AND NOT cruza) AS sin_correspondencia,
               count(*) FILTER (WHERE NOT vacio(documento) AND NOT cruza
                                AND doc_n IN (SELECT documento FROM externos)) AS de_personas_no_inscritas
        FROM eventos GROUP BY conjunto ORDER BY conjunto""").fetchall()
    columnas = ["conjunto", "registros", "sin_documento", "cruzan_tal_cual", "cruzan_normalizando",
                "sin_correspondencia", "de_personas_no_inscritas"]
    return [dict(zip(columnas, f)) for f in filas]


def privacidad(con) -> dict:
    observaciones = con.execute(r"""
        SELECT count(*) FILTER (WHERE NOT vacio(observaciones)),
               count(*) FILTER (WHERE regexp_matches(coalesce(observaciones, ''), '3[0-9]{9}|[0-9]{7,10}'))
        FROM eventos WHERE conjunto = 'Visitas'""").fetchall()[0]
    menores = con.execute("""
        SELECT conjunto, count(*) FILTER (WHERE es_menor_pg) FROM eventos WHERE cruza GROUP BY conjunto ORDER BY 1
    """).fetchall()
    beneficiarios_menores = con.execute("SELECT count(*) FILTER (WHERE es_menor_de_edad), count(*) FROM benef").fetchall()[0]
    return {
        "observaciones_con_texto": observaciones[0],
        "observaciones_con_numero_de_telefono_o_documento": observaciones[1],
        "registros_de_eventos_de_menores": dict(menores),
        "beneficiarios_menores_de_edad": beneficiarios_menores[0],
        "beneficiarios_registrados": beneficiarios_menores[1],
    }


def indicadores_negocio(con, carpeta_referencia: Path, corte: str) -> dict:
    con.execute(f"""
        CREATE OR REPLACE TABLE ref AS
        SELECT fuente, objeto, clave, registro::JSON AS r
        FROM read_parquet('{carpeta_referencia / 'referencia.parquet'}');
        CREATE OR REPLACE TABLE ref_eventos AS
        SELECT objeto,
               coalesce(r->>'$.documento', r->>'$.beneficiario.documento', r->>'$.Cedula') AS documento,
               fecha_interp(coalesce(r->>'$.fecha', r->>'$.fecha_visita', r->>'$.fecha_tamizaje', r->>'$.Fecha')) AS fecha_d
        FROM ref WHERE fuente IN ('mongo', 'csv');
        CREATE OR REPLACE TABLE ref_poblacion AS
        SELECT DISTINCT (b.r->>'$.beneficiario_id')::INTEGER AS id, b.r->>'$.documento' AS documento
        FROM ref i JOIN ref b ON b.objeto = 'beneficiarios'
             AND (b.r->>'$.beneficiario_id') = (i.r->>'$.beneficiario_id')
        WHERE i.objeto = 'inscripciones' AND i.r->>'$.estado' = 'activa'
          AND (i.r->>'$.fecha_inscripcion')::DATE <= DATE '{corte}' - INTERVAL 90 DAY
          AND (i.r->>'$.programa_id')::INTEGER IN
              (SELECT programa_id FROM pg_programas WHERE codigo IN ('SAL01', 'INF01', 'FAM01', 'MAY01'));
    """)
    cobertura = con.execute("""
        SELECT (SELECT count(DISTINCT documento) FROM ref_eventos),
               (SELECT count(DISTINCT documento) FROM eventos WHERE NOT vacio(documento)),
               (SELECT count(DISTINCT doc_n) FROM eventos),
               (SELECT count(*) FROM ref WHERE objeto = 'beneficiarios'),
               (SELECT count(*) FROM benef),
               (SELECT count(DISTINCT doc_n) FROM benef)""").fetchall()[0]
    limite = f"DATE '{corte}' - INTERVAL 90 DAY"
    seguimiento = con.execute(f"""
        WITH ref_ultima AS (
            SELECT p.id, max(v.fecha_d) AS ultima FROM ref_poblacion p
            LEFT JOIN ref_eventos v ON v.objeto = 'visitas_domiciliarias' AND v.documento = p.documento
            GROUP BY p.id),
        visitas_crudo AS (
            SELECT documento, CAST(CASE variante WHEN 'v1' THEN try_strptime(fecha, '%d/%m/%Y')
                                                 ELSE try_strptime(fecha, '%Y-%m-%d') END AS DATE) AS f
            FROM eventos WHERE conjunto = 'Visitas'),
        crudo AS (
            SELECT p.id, max(v.f) AS ultima FROM ref_poblacion p
            JOIN pg_beneficiarios b ON b.beneficiario_id = p.id
            LEFT JOIN visitas_crudo v ON v.documento = b.documento
            GROUP BY p.id),
        normalizado AS (
            SELECT p.id, max(e.fecha_d) AS ultima FROM ref_poblacion p
            JOIN pg_beneficiarios b ON b.beneficiario_id = p.id
            LEFT JOIN eventos e ON e.conjunto = 'Visitas' AND e.doc_n = doc_norm(b.documento)
            GROUP BY p.id),
        marcas AS (
            SELECT r.id,
                   coalesce(r.ultima < {limite}, TRUE) AS pendiente_ref,
                   coalesce(c.ultima < {limite}, TRUE) AS pendiente_crudo,
                   coalesce(n.ultima < {limite}, TRUE) AS pendiente_norm
            FROM ref_ultima r JOIN crudo c USING (id) JOIN normalizado n USING (id))
        SELECT count(*), count(*) FILTER (WHERE pendiente_ref),
               count(*) FILTER (WHERE pendiente_crudo), count(*) FILTER (WHERE pendiente_crudo AND NOT pendiente_ref),
               count(*) FILTER (WHERE pendiente_ref AND NOT pendiente_crudo),
               count(*) FILTER (WHERE pendiente_norm), count(*) FILTER (WHERE pendiente_norm AND NOT pendiente_ref),
               count(*) FILTER (WHERE pendiente_ref AND NOT pendiente_norm)
        FROM marcas""").fetchall()[0]
    return {
        "cobertura": {
            "personas_atendidas_referencia": cobertura[0],
            "documentos_distintos_tal_cual": cobertura[1],
            "documentos_distintos_normalizados": cobertura[2],
        },
        "registro_de_beneficiarios": {
            "personas_referencia": cobertura[3],
            "filas_en_el_sistema": cobertura[4],
            "documentos_distintos_normalizados": cobertura[5],
        },
        "seguimiento_90_dias": {
            "poblacion_con_inscripcion_activa": seguimiento[0],
            "pendientes_referencia": seguimiento[1],
            "pendientes_con_datos_tal_cual": seguimiento[2],
            "falsas_alarmas_tal_cual": seguimiento[3],
            "omitidos_tal_cual": seguimiento[4],
            "pendientes_normalizando_documento_y_fecha": seguimiento[5],
            "falsas_alarmas_normalizando": seguimiento[6],
            "omitidos_normalizando": seguimiento[7],
        },
    }
