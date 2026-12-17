"""Perfilado de las fuentes: vistas de trabajo, indicadores de calidad (Tabla 4 del ACA 1) y reglas de detección.

Principio: se mide el dato tal como está guardado. Para saber que dos registros son de la misma persona
se normaliza el documento en memoria (solo dígitos), pero ningún valor de las fuentes se modifica.
"""
import csv
import json
from pathlib import Path

from .fuentes import canonico

MACROS = r"""
CREATE OR REPLACE MACRO vacio(x) AS (x IS NULL OR trim(CAST(x AS VARCHAR)) = '');
CREATE OR REPLACE MACRO doc_norm(x) AS nullif(regexp_replace(coalesce(CAST(x AS VARCHAR), ''), '[^0-9]', '', 'g'), '');
CREATE OR REPLACE MACRO formato_fecha(x) AS CASE
    WHEN vacio(x) THEN 'vacía'
    WHEN regexp_full_match(x, '[0-9]{2}/[0-9]{2}/[0-9]{4}') THEN 'dd/mm/aaaa'
    WHEN regexp_full_match(x, '[0-9]{4}-[0-9]{2}-[0-9]{2}') THEN 'aaaa-mm-dd'
    WHEN regexp_full_match(x, '[0-9]{2}-[0-9]{2}-[0-9]{4}') THEN 'mm-dd-aaaa'
    ELSE 'otro' END;
CREATE OR REPLACE MACRO fecha_interp(x) AS CAST(coalesce(
    try_strptime(x, '%d/%m/%Y'), try_strptime(x, '%Y-%m-%d'), try_strptime(x, '%m-%d-%Y')) AS DATE);
CREATE OR REPLACE MACRO afirmativo(x) AS lower(trim(coalesce(CAST(x AS VARCHAR), ''))) IN ('true', 'si', 's');
CREATE OR REPLACE MACRO mascara(x) AS
    regexp_replace(regexp_replace(CAST(x AS VARCHAR), '[0-9]', '9', 'g'), '[^9 ./:-]', 'A', 'g');
"""

EVENTOS = r"""
CREATE OR REPLACE TABLE eventos_base AS
SELECT 'Visitas' AS conjunto, 'mongo' AS fuente, 'visitas_domiciliarias' AS objeto,
       'v' || (doc->>'$.version') AS variante, _id AS clave, orden,
       coalesce(doc->>'$.documento', doc->>'$.beneficiario.documento') AS documento,
       coalesce(doc->>'$.nombre_beneficiario', doc->>'$.beneficiario.nombre_completo') AS nombre,
       coalesce(doc->>'$.fecha', doc->>'$.fecha_visita') AS fecha,
       coalesce(doc->>'$.promotor', doc->>'$.promotor_codigo') AS promotor,
       coalesce(doc->>'$.programa', doc->>'$.programa_codigo') AS programa,
       coalesce(doc->>'$.barrio', doc->>'$.ubicacion.barrio') AS barrio,
       coalesce(doc->>'$.telefono', doc->>'$.contacto.telefono') AS telefono,
       coalesce(doc->>'$.autoriza_tratamiento', doc->>'$.consentimiento.tratamiento_datos') AS autoriza,
       coalesce(doc->>'$.motivo', doc->>'$.tipo_visita') AS motivo,
       coalesce(doc->>'$.duracion_min', doc->>'$.duracion_minutos') AS duracion,
       doc->>'$.observaciones' AS observaciones
FROM mongo_visitas_domiciliarias
UNION ALL BY NAME
SELECT 'Tamizajes' AS conjunto, 'mongo' AS fuente, 'tamizajes_salud' AS objeto,
       'v' || (doc->>'$.version') AS variante, _id AS clave, orden,
       coalesce(doc->>'$.documento', doc->>'$.beneficiario.documento') AS documento,
       coalesce(doc->>'$.nombre', doc->>'$.beneficiario.nombre_completo') AS nombre,
       coalesce(doc->>'$.fecha', doc->>'$.fecha_tamizaje') AS fecha,
       coalesce(doc->>'$.promotor', doc->>'$.promotor_codigo') AS promotor,
       coalesce(doc->>'$.autoriza_datos_sensibles', doc->>'$.consentimiento.datos_sensibles') AS autoriza,
       coalesce(doc->>'$.talla_cm', doc->>'$.mediciones.talla_cm') AS talla,
       coalesce(doc->>'$.peso_kg', doc->>'$.mediciones.peso_kg') AS peso,
       coalesce(doc->>'$.imc', doc->>'$.mediciones.imc') AS imc,
       coalesce(split_part(doc->>'$.tension_arterial', '/', 1), doc->>'$.mediciones.presion_sistolica') AS sistolica,
       coalesce(split_part(doc->>'$.tension_arterial', '/', 2), doc->>'$.mediciones.presion_diastolica') AS diastolica,
       coalesce(doc->>'$.resultado', doc->>'$.clasificacion') AS resultado
FROM mongo_tamizajes_salud
UNION ALL BY NAME
SELECT 'Asistencia' AS conjunto, 'csv' AS fuente, archivo AS objeto, archivo AS variante,
       archivo || ':' || fila AS clave, fila AS orden, documento, nombre_asistente AS nombre, fecha,
       codigo_taller AS taller, autoriza_datos AS autoriza
FROM csv_norte
UNION ALL BY NAME
SELECT 'Asistencia' AS conjunto, 'csv' AS fuente, archivo AS objeto, archivo AS variante,
       archivo || ':' || fila AS clave, fila AS orden, "Cedula" AS documento, "Nombre y apellidos" AS nombre,
       "Fecha" AS fecha, "Taller" AS taller, "Autoriza tratamiento" AS autoriza
FROM csv_sur;

CREATE OR REPLACE TABLE benef AS
SELECT 'Beneficiarios' AS conjunto, 'beneficiarios:' || b.beneficiario_id AS clave, b.beneficiario_id AS orden,
       b.documento, concat_ws(' ', b.nombres, b.apellidos) AS nombre, b.nombres, b.apellidos, b.fecha_nacimiento,
       b.sexo, b.tipo_documento, b.telefono, b.es_menor_de_edad, b.autoriza_tratamiento, b.hogar_id, h.barrio,
       doc_norm(b.documento) AS doc_n
FROM pg_beneficiarios b LEFT JOIN pg_hogares h USING (hogar_id);

-- Una persona por documento normalizado: el primer registro que se creó en el sistema de inscripción.
CREATE OR REPLACE TABLE personas_pg AS
SELECT doc_n, arg_min(nombre, orden) AS nombre, arg_min(telefono, orden) AS telefono,
       arg_min(barrio, orden) AS barrio, arg_min(es_menor_de_edad, orden) AS es_menor, min(orden) AS beneficiario_id
FROM benef WHERE doc_n IS NOT NULL GROUP BY doc_n;

CREATE OR REPLACE TABLE formatos AS
SELECT conjunto, variante, formato_fecha(fecha) AS formato, count(*) AS registros
FROM eventos_base GROUP BY ALL;

-- El formato esperado de cada fuente y versión es el que usa la mayoría de sus registros.
CREATE OR REPLACE TABLE formato_esperado AS
SELECT conjunto, variante, arg_max(formato, registros) AS formato
FROM formatos WHERE formato <> 'vacía' GROUP BY ALL;

CREATE OR REPLACE TABLE eventos AS
SELECT e.*, doc_norm(e.documento) AS doc_n, fecha_interp(e.fecha) AS fecha_d, formato_fecha(e.fecha) AS formato,
       f.formato AS formato_previsto, p.doc_n IS NOT NULL AS cruza, p.nombre AS nombre_pg, p.barrio AS barrio_pg,
       p.telefono AS telefono_pg, p.es_menor AS es_menor_pg, p.beneficiario_id
FROM eventos_base e
LEFT JOIN formato_esperado f USING (conjunto, variante)
LEFT JOIN personas_pg p ON p.doc_n = doc_norm(e.documento);

CREATE OR REPLACE TABLE duplicados AS
SELECT conjunto, clave, row_number() OVER grupo AS posicion, count(*) OVER grupo AS tamano
FROM eventos WHERE doc_n IS NOT NULL AND fecha_d IS NOT NULL
WINDOW grupo AS (PARTITION BY conjunto, objeto, doc_n, fecha_d, coalesce(promotor, ''), coalesce(taller, '')
                 ORDER BY orden)
UNION ALL
SELECT conjunto, clave, row_number() OVER grupo, count(*) OVER grupo
FROM benef WHERE doc_n IS NOT NULL
WINDOW grupo AS (PARTITION BY doc_n ORDER BY orden);
"""

TALLERES_SUR = ("Hábitos de vida saludable", "Pautas de crianza", "Emprendimiento y empleabilidad",
                "Convivencia y manejo de conflictos", "Actividad física para el adulto mayor")

DOCUMENTO = "regexp_full_match(documento, '[0-9]{6,10}')"
MOVIL = "regexp_full_match(telefono, '3[0-9]{9}')"
FECHA = "formato = formato_previsto AND fecha_d BETWEEN DATE '2026-01-01' AND DATE '{corte}'"
PROMOTOR = "regexp_full_match(promotor, 'P(0[1-9]|1[0-2])')"

# (conjunto, campo, columna, condición de validez). Se evalúan solo los valores no vacíos.
REGLAS_VALIDEZ = [
    ("Beneficiarios", "documento", "documento", DOCUMENTO),
    ("Beneficiarios", "telefono", "telefono", MOVIL),
    ("Beneficiarios", "sexo", "sexo", "sexo IN ('F', 'M')"),
    ("Beneficiarios", "tipo_documento", "tipo_documento", "tipo_documento IN ('RC', 'TI', 'CC', 'CE', 'PPT')"),
    ("Beneficiarios", "fecha_nacimiento", "fecha_nacimiento",
     "fecha_nacimiento BETWEEN DATE '1920-01-01' AND DATE '{corte}'"),
    ("Visitas", "documento", "documento", DOCUMENTO),
    ("Visitas", "fecha", "fecha", FECHA),
    ("Visitas", "promotor", "promotor", PROMOTOR),
    ("Visitas", "telefono", "telefono", MOVIL),
    ("Visitas", "motivo", "motivo",
     "(variante = 'v1' AND motivo IN ('ingreso', 'seguimiento', 'tamizaje', 'cierre')) OR "
     "(variante = 'v2' AND motivo IN ('INGRESO', 'SEGUIMIENTO', 'TAMIZAJE', 'EGRESO'))"),
    ("Visitas", "duracion", "duracion", "try_cast(duracion AS INTEGER) BETWEEN 5 AND 240"),
    ("Tamizajes", "documento", "documento", DOCUMENTO),
    ("Tamizajes", "fecha", "fecha", FECHA),
    ("Tamizajes", "promotor", "promotor", PROMOTOR),
    ("Tamizajes", "talla", "talla", "try_cast(talla AS DOUBLE) BETWEEN 135 AND 200"),
    ("Tamizajes", "peso", "peso", "try_cast(peso AS DOUBLE) BETWEEN 30 AND 180"),
    ("Tamizajes", "imc", "imc", "try_cast(imc AS DOUBLE) BETWEEN 15 AND 50"),
    ("Tamizajes", "sistolica", "sistolica", "try_cast(sistolica AS INTEGER) BETWEEN 80 AND 220"),
    ("Tamizajes", "diastolica", "diastolica", "try_cast(diastolica AS INTEGER) BETWEEN 45 AND 130"),
    ("Tamizajes", "resultado", "resultado",
     "(variante = 'v1' AND resultado IN ('normal', 'alerta', 'remision')) OR "
     "(variante = 'v2' AND resultado IN ('sin_riesgo', 'riesgo', 'remitido'))"),
    ("Asistencia", "documento", "documento", DOCUMENTO),
    ("Asistencia", "fecha", "fecha", FECHA),
    ("Asistencia", "taller", "taller",
     "(objeto = 'asistencia_norte.csv' AND taller IN ('T01', 'T02', 'T03', 'T04', 'T05')) OR "
     f"(objeto = 'asistencia_sur.csv' AND taller IN {TALLERES_SUR})"),
    ("Asistencia", "autoriza", "autoriza",
     "(objeto = 'asistencia_norte.csv' AND autoriza IN ('SI', 'NO')) OR "
     "(objeto = 'asistencia_sur.csv' AND autoriza IN ('S', 'N'))"),
]

CONJUNTOS = ["Beneficiarios", "Visitas", "Tamizajes", "Asistencia"]
METAS = {"Completitud": 95.0, "Unicidad": 99.0, "Validez": 98.0, "Consistencia": 95.0, "Exactitud": 95.0,
         "Trazabilidad": 100.0}
CONTROL_TRAZABILIDAD = {"_fuente", "_lote_id", "_fecha_carga"}


def preparar(con) -> None:
    con.execute(MACROS)
    con.execute(EVENTOS)


def leer_clasificacion(ruta: Path) -> list[dict]:
    with open(ruta, encoding="utf-8", newline="") as archivo:
        return list(csv.DictReader(archivo))


def _tabla_y_expresion(fila: dict) -> tuple[str, str, str]:
    """Tabla, expresión y filtro para leer un campo clasificado en la base de trabajo."""
    if fila["fuente"] == "postgres":
        return f"pg_{fila['objeto']}", f'CAST("{fila["campo"]}" AS VARCHAR)', "TRUE"
    if fila["fuente"] == "mongo":
        return (f"mongo_{fila['objeto']}", f"doc->>'$.{fila['campo']}'",
                f"doc->>'$.version' = '{fila['version']}'")
    sede = fila["objeto"].removeprefix("asistencia_").removesuffix(".csv")
    return f"csv_{sede}", f'"{fila["campo"]}"', "TRUE"


CONJUNTO_DE = {("postgres", "beneficiarios"): "Beneficiarios", ("mongo", "visitas_domiciliarias"): "Visitas",
               ("mongo", "tamizajes_salud"): "Tamizajes", ("csv", "asistencia_norte.csv"): "Asistencia",
               ("csv", "asistencia_sur.csv"): "Asistencia"}


def inventario(con, clasificacion: list[dict]) -> list[dict]:
    """Perfil por campo: registros, vacíos, valores distintos y la forma más común del valor."""
    salida = []
    for fila in clasificacion:
        tabla, expr, filtro = _tabla_y_expresion(fila)
        # La forma del valor solo se reporta donde el formato importa; de nombres y direcciones no se publica.
        mascara = (fila["tipo"] == "texto" and fila["campo"] not in ("observaciones", "_id")
                   and (fila["clasificacion"] != "pii"
                        or fila["campo"].split(".")[-1] in ("documento", "telefono", "Cedula")))
        registros, vacios, distintos = con.execute(f"""
            SELECT count(*), count(*) FILTER (WHERE vacio({expr})), count(DISTINCT {expr})
            FROM {tabla} WHERE {filtro}""").fetchall()[0]
        principal, participacion = None, None
        if mascara and registros:
            principal, n = (con.execute(f"""
                SELECT mascara({expr}) AS m, count(*) AS n FROM {tabla}
                WHERE {filtro} AND NOT vacio({expr}) GROUP BY m ORDER BY n DESC, m LIMIT 1""").fetchall()
                            or [(None, 0)])[0]
            participacion = round(100 * n / max(1, registros - vacios), 1) if principal else None
        salida.append(dict(fila, registros=registros, vacios=vacios,
                           porcentaje_vacios=round(100 * vacios / registros, 2) if registros else None,
                           valores_distintos=distintos, forma_principal=principal,
                           porcentaje_forma_principal=participacion))
    return salida


def campos_sin_clasificar(columnas_pg, rutas_mongo, info_csv, clasificacion) -> list[str]:
    clasificados = {(f["fuente"], f["objeto"], f["version"], f["campo"]) for f in clasificacion}
    faltan = []
    for tabla, columna, _ in columnas_pg:
        if ("postgres", tabla, "", columna) not in clasificados:
            faltan.append(f"postgres.{tabla}.{columna}")
    for coleccion, presentes in rutas_mongo.items():
        for (version, ruta) in presentes:
            if ("mongo", coleccion, str(version), ruta) not in clasificados:
                faltan.append(f"mongo.{coleccion}.v{version}.{ruta}")
    for archivo, datos in info_csv.items():
        if not archivo.endswith(".csv"):
            continue
        for columna in datos["columnas"]:
            if ("csv", archivo, "", columna) not in clasificados:
                faltan.append(f"csv.{archivo}.{columna}")
    return sorted(set(faltan))


def completitud(con, clasificacion: list[dict]) -> dict[str, tuple[int, int]]:
    """Campos obligatorios con valor y campos obligatorios esperados, por conjunto."""
    totales: dict[str, list[int]] = {c: [0, 0] for c in CONJUNTOS}
    for fila in clasificacion:
        conjunto = CONJUNTO_DE.get((fila["fuente"], fila["objeto"]))
        if not conjunto or fila["obligatorio"] != "si":
            continue
        tabla, expr, filtro = _tabla_y_expresion(fila)
        con_valor, esperados = con.execute(
            f"SELECT count(*) FILTER (WHERE NOT vacio({expr})), count(*) FROM {tabla} WHERE {filtro}").fetchall()[0]
        totales[conjunto][0] += con_valor
        totales[conjunto][1] += esperados
    return {c: tuple(v) for c, v in totales.items()}


def unicidad(con) -> dict[str, tuple[int, int]]:
    """Registros que no repiten a otro (1 - duplicados / total) por conjunto."""
    salida = {}
    for conjunto in CONJUNTOS:
        tabla = "benef" if conjunto == "Beneficiarios" else "eventos"
        total = con.execute(f"SELECT count(*) FROM {tabla} WHERE conjunto = ?", [conjunto]).fetchall()[0][0]
        repetidos = con.execute("SELECT count(*) FROM duplicados WHERE conjunto = ? AND posicion > 1",
                                [conjunto]).fetchall()[0][0]
        salida[conjunto] = (total - repetidos, total)
    return salida


def validez(con, corte: str) -> tuple[dict[str, tuple[int, int]], list[dict]]:
    por_campo, totales = [], {c: [0, 0] for c in CONJUNTOS}
    for conjunto, campo, columna, condicion in REGLAS_VALIDEZ:
        tabla = "benef" if conjunto == "Beneficiarios" else "eventos"
        cond = condicion.replace("{corte}", corte)
        evaluados, validos = con.execute(f"""
            SELECT count(*) FILTER (WHERE NOT vacio({columna})),
                   count(*) FILTER (WHERE NOT vacio({columna}) AND coalesce(({cond}), FALSE))
            FROM {tabla} WHERE conjunto = ?""", [conjunto]).fetchall()[0]
        por_campo.append(dict(conjunto=conjunto, campo=campo, evaluados=evaluados, validos=validos,
                              invalidos=evaluados - validos,
                              porcentaje_validos=round(100 * validos / evaluados, 2) if evaluados else None))
        totales[conjunto][0] += validos
        totales[conjunto][1] += evaluados
    return {c: tuple(v) for c, v in totales.items()}, por_campo


def consistencia(con, corte: str) -> dict[str, tuple[int, int]]:
    """Registros cruzados con el sistema de inscripción cuyos atributos coinciden, tal como están escritos."""
    igual = "(vacio({a}) OR vacio({b}) OR {a} = {b})"
    reglas = {
        "Visitas": " AND ".join(igual.format(a=a, b=b) for a, b in
                                [("nombre", "nombre_pg"), ("barrio", "barrio_pg"), ("telefono", "telefono_pg")]),
        "Tamizajes": igual.format(a="nombre", b="nombre_pg"),
        "Asistencia": igual.format(a="nombre", b="nombre_pg"),
    }
    salida = {}
    for conjunto, regla in reglas.items():
        salida[conjunto] = con.execute(f"""
            SELECT count(*) FILTER (WHERE {regla}), count(*) FROM eventos WHERE conjunto = ? AND cruza""",
                                       [conjunto]).fetchall()[0]
    # En el sistema de inscripción se revisa la coherencia interna: marca de menor y tipo de documento según la edad.
    salida["Beneficiarios"] = con.execute(f"""
        WITH e AS (SELECT *, date_sub('year', fecha_nacimiento, DATE '{corte}') AS anios
                   FROM benef WHERE fecha_nacimiento IS NOT NULL)
        SELECT count(*) FILTER (WHERE es_menor_de_edad = (anios < 18)
               AND (tipo_documento IN ('PPT', 'CE')
                    OR (anios < 7 AND tipo_documento = 'RC') OR (anios BETWEEN 7 AND 17 AND tipo_documento = 'TI')
                    OR (anios >= 18 AND tipo_documento = 'CC'))), count(*) FROM e""").fetchall()[0]
    return salida


def exactitud(con, carpeta_referencia: Path) -> dict[str, tuple[int, int]]:
    """Registros idénticos a la copia de referencia del generador. Las copias duplicadas no tienen referencia."""
    referencia = {(o, c): r for o, c, r in con.execute(
        f"SELECT objeto, clave, registro FROM read_parquet('{carpeta_referencia / 'referencia.parquet'}')").fetchall()}
    filas_csv = {(a, f): u for a, f, u in con.execute(
        f"SELECT archivo, fila, uid FROM read_parquet('{carpeta_referencia / 'csv_filas.parquet'}')").fetchall()}
    salida = {}

    cursor = con.execute("SELECT * FROM pg_beneficiarios ORDER BY beneficiario_id")
    columnas = [d[0] for d in cursor.description]
    correctos = comparados = 0
    for fila in cursor.fetchall():
        registro = dict(zip(columnas, fila))
        ref = referencia.get(("beneficiarios", f"beneficiarios:{registro['beneficiario_id']}"))
        if ref is not None:
            comparados += 1
            correctos += canonico(registro) == ref
    salida["Beneficiarios"] = (correctos, comparados)

    for conjunto, coleccion in (("Visitas", "visitas_domiciliarias"), ("Tamizajes", "tamizajes_salud")):
        correctos = comparados = 0
        for _id, doc in con.execute(f"SELECT _id, doc FROM mongo_{coleccion}").fetchall():
            ref = referencia.get((coleccion, _id))
            if ref is not None:
                comparados += 1
                correctos += canonico(json.loads(doc)) == ref
        salida[conjunto] = (correctos, comparados)

    correctos = comparados = 0
    for sede in ("norte", "sur"):
        cursor = con.execute(f"SELECT * FROM csv_{sede} ORDER BY fila")
        columnas = [d[0] for d in cursor.description]
        for fila in cursor.fetchall():
            registro = dict(zip(columnas, fila))
            uid = filas_csv.get((registro.pop("archivo"), registro.pop("fila")))
            ref = referencia.get((f"asistencia_{sede}.csv", uid))
            if ref is not None:
                comparados += 1
                correctos += canonico(registro) == ref
    salida["Asistencia"] = (correctos, comparados)
    return salida


def trazabilidad(con) -> dict[str, tuple[int, int]]:
    """Registros con fuente, lote y fecha de carga. Las fuentes no guardan esas columnas: se agregan en Bronze."""
    tablas = {"Beneficiarios": "pg_beneficiarios", "Visitas": "mongo_visitas_domiciliarias",
              "Tamizajes": "mongo_tamizajes_salud", "Asistencia": "eventos"}
    salida = {}
    for conjunto, tabla in tablas.items():
        columnas = {c[0] for c in con.execute(f"DESCRIBE {tabla}").fetchall()}
        total = con.execute(
            f"SELECT count(*) FROM {tabla}" + (" WHERE conjunto = 'Asistencia'" if tabla == "eventos" else "")
        ).fetchall()[0][0]
        salida[conjunto] = (total if CONTROL_TRAZABILIDAD <= columnas else 0, total)
    return salida


def linea_base(con, clasificacion, corte, carpeta_referencia) -> tuple[list[dict], list[dict]]:
    medidas = {
        "Completitud": completitud(con, clasificacion),
        "Unicidad": unicidad(con),
        "Validez": None,
        "Consistencia": consistencia(con, corte),
        "Exactitud": exactitud(con, carpeta_referencia),
        "Trazabilidad": trazabilidad(con),
    }
    medidas["Validez"], por_campo = validez(con, corte)
    filas = []
    for indicador, por_conjunto in medidas.items():
        for conjunto in CONJUNTOS:
            numerador, denominador = por_conjunto[conjunto]
            filas.append(dict(indicador=indicador, conjunto=conjunto, numerador=numerador, denominador=denominador,
                              valor=round(100 * numerador / denominador, 2) if denominador else None,
                              meta=METAS[indicador]))
    return filas, por_campo
