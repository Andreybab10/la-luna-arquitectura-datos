"""Fichas técnicas de las tres fuentes (Fase 1, paso 6), con los números del último diagnóstico."""
from collections import Counter
from pathlib import Path

NIVELES = {"pii": ("personal identificable", "personales identificables"), "sensible": ("sensible", "sensibles"),
           "interno": ("interno", "internos"), "publicable": ("agregado publicable", "agregados publicables")}


def _n(x) -> str:
    return f"{x:,}".replace(",", ".")


def _campos(inventario: list[dict], fuente: str) -> str:
    filas = [f for f in inventario if f["fuente"] == fuente]
    conteo = Counter(f["clasificacion"] for f in filas)
    partes = [f"{conteo[k]} {singular if conteo[k] == 1 else plural}"
              for k, (singular, plural) in NIVELES.items() if conteo[k]]
    return f"{len(filas)} campos clasificados: " + ", ".join(partes)


def _calidad(linea_base: list[dict], conjuntos: list[str]) -> str:
    partes = []
    for conjunto in conjuntos:
        valores = {f["indicador"]: f["valor"] for f in linea_base if f["conjunto"] == conjunto}
        partes.append(f"{conjunto}: " + "; ".join(f"{k.lower()} {v:.1f} %".replace(".", ",") for k, v in valores.items()))
    return "<br>".join(partes)


def _tabla(filas: list[tuple[str, str]]) -> str:
    return "| Atributo | Valor |\n|---|---|\n" + "\n".join(f"| {a} | {v} |" for a, v in filas) + "\n"


def escribir(ruta: Path, generacion: dict, inventario: list[dict], linea_base: list[dict], formatos: list[dict],
             info_csv: dict, correspondencia: list[dict], privacidad: dict, corte: str, periodos: dict) -> None:
    cargados = generacion.get("registros_cargados", {})
    corr = {c["conjunto"]: c for c in correspondencia}
    menores, registrados = privacidad["beneficiarios_menores_de_edad"], privacidad["beneficiarios_registrados"]

    pg = _tabla([
        ("Fuente", "Sistema de inscripción en PostgreSQL 17, base `inscripcion`"),
        ("Qué simula", "La base relacional heredada donde la oficina registra hogares, personas e inscripciones"),
        ("Objetos y volumen", ", ".join(f"`{k.split('.')[1]}` {_n(v)}" for k, v in cargados.items()
                                        if k.startswith("postgres."))),
        ("Qué es un registro", "En `beneficiarios`, una persona; en `inscripciones`, una persona en un programa"),
        ("Periodo", f"Personas registradas entre {periodos['Beneficiarios'][0]} y {periodos['Beneficiarios'][1]}"),
        ("Actualización prevista", "Continua: cada inscripción o novedad se registra el día en que ocurre"),
        ("Identificador de la persona", "`documento`, guardado como texto, y `beneficiario_id`, interno del sistema"),
        ("Relación con otras fuentes", "`documento` se cruza con el documento de los formularios y de las "
                                       "planillas; `promotores.codigo` con el promotor de los formularios; "
                                       "`programas` con el programa de las visitas y con el taller de las planillas"),
        ("Campos", _campos(inventario, "postgres")),
        ("Menores de edad", f"{_n(menores)} de {_n(registrados)} filas de beneficiarios"),
        ("Acceso para el diagnóstico", "Usuario `lector`, con permiso solo de consulta"),
        ("Línea base de calidad", _calidad(linea_base, ["Beneficiarios"])),
    ])

    v1 = sum(f["registros"] for f in formatos if f["variante"] == "v1")
    v2 = sum(f["registros"] for f in formatos if f["variante"] == "v2")
    mongo = _tabla([
        ("Fuente", "Formularios de campo en MongoDB 8.0, base `la_luna_campo`"),
        ("Qué simula", "Los formularios que los promotores llenan en el celular durante las visitas"),
        ("Objetos y volumen", ", ".join(f"`{k.split('.')[1]}` {_n(v)}" for k, v in cargados.items()
                                        if k.startswith("mongo."))),
        ("Qué es un registro", "Un documento JSON por visita o por tamizaje"),
        ("Versiones del formulario", f"Versión 1 hasta el 30 de junio de 2026 y versión 2 desde el 1 de julio "
                                     f"({_n(v1)} y {_n(v2)} registros entre las dos colecciones). La versión 2 "
                                     "anida el documento y el nombre, renombra la fecha y cambia el dominio del "
                                     "motivo y del resultado"),
        ("Formato de fecha propio", "Versión 1: dd/mm/aaaa. Versión 2: aaaa-mm-dd"),
        ("Periodo", f"Visitas entre {periodos['Visitas'][0]} y {periodos['Visitas'][1]}; tamizajes entre "
                    f"{periodos['Tamizajes'][0]} y {periodos['Tamizajes'][1]}"),
        ("Actualización prevista", f"Diaria en días hábiles. Hay capturas en {periodos['Visitas'][2]} meses distintos"),
        ("Identificador de la persona", "`documento` (v1) o `beneficiario.documento` (v2), escrito por el promotor"),
        ("Relación con otras fuentes", f"Cruzan con el sistema de inscripción {_n(corr['Visitas']['cruzan_normalizando'])} "
                                       f"de {_n(corr['Visitas']['registros'])} visitas y "
                                       f"{_n(corr['Tamizajes']['cruzan_normalizando'])} de "
                                       f"{_n(corr['Tamizajes']['registros'])} tamizajes, después de dejar solo "
                                       "los dígitos del documento"),
        ("Campos", _campos(inventario, "mongo")),
        ("Datos sensibles", "Mediciones y resultado de los tamizajes; texto libre de las observaciones. "
                            f"{privacidad['observaciones_con_numero_de_telefono_o_documento']} observaciones "
                            "contienen un número de teléfono o de documento"),
        ("Acceso para el diagnóstico", "Usuario `lector`, con rol de solo lectura sobre `la_luna_campo`"),
        ("Línea base de calidad", _calidad(linea_base, ["Visitas", "Tamizajes"])),
    ])

    norte, sur = info_csv["asistencia_norte.csv"], info_csv["asistencia_sur.csv"]
    archivos = _tabla([
        ("Fuente", "Planillas de asistencia a talleres en archivos CSV, uno por sede"),
        ("Qué simula", "La planilla que cada sede exporta de su hoja de cálculo y envía a la oficina"),
        ("Objetos y volumen", f"`asistencia_norte.csv` {_n(norte['filas'])} filas; "
                              f"`asistencia_sur.csv` {_n(sur['filas'])} filas"),
        ("Qué es un registro", "La asistencia de una persona a una sesión de un taller"),
        ("Estructura de cada sede", f"Norte: separador `{norte['separador_detectado']}`, fin de línea "
                                    f"{norte['fin_de_linea']}, {len(norte['columnas'])} columnas, fecha aaaa-mm-dd, "
                                    "taller como código. Sur: separador "
                                    f"`{sur['separador_detectado']}`, fin de línea {sur['fin_de_linea']}"
                                    f"{', con marca BOM' if sur['marca_bom_utf8'] else ''}, "
                                    f"{len(sur['columnas'])} columnas, fecha dd/mm/aaaa, taller como nombre"),
        ("Periodo", f"Sesiones entre {periodos['Asistencia'][0]} y {periodos['Asistencia'][1]}"),
        ("Actualización prevista", "Mensual: cada sede envía su archivo completo y reemplaza el anterior"),
        ("Identificador de la persona", "`documento` en Norte y `Cedula` en Sur"),
        ("Relación con otras fuentes", f"Cruzan con el sistema de inscripción "
                                       f"{_n(corr['Asistencia']['cruzan_normalizando'])} de "
                                       f"{_n(corr['Asistencia']['registros'])} filas; "
                                       f"{_n(corr['Asistencia']['de_personas_no_inscritas'])} filas son de "
                                       "personas de la comunidad que no están inscritas"),
        ("Campos", _campos(inventario, "csv")),
        ("Acceso para el diagnóstico", "Lectura de los archivos; el contenedor no los modifica"),
        ("Línea base de calidad", _calidad(linea_base, ["Asistencia"])),
    ])

    texto = (
        "# Fichas técnicas de las fuentes\n\n"
        f"Corte del {corte}. Conjunto sintético `{generacion.get('conjunto')}`. Este archivo lo escribe "
        "`python -m diagnostico`; los números cambian si cambian la semilla o el tamaño.\n\n"
        "Los porcentajes de calidad son la línea base antes de integrar: se calculan sobre los datos tal como "
        "están guardados en cada fuente. La trazabilidad es 0 % porque ninguna fuente registra lote ni fecha "
        "de carga; esas columnas se agregan al cargar Bronze (hito H3).\n\n"
        "## 1. Sistema de inscripción (PostgreSQL)\n\n" + pg +
        "\n## 2. Formularios de campo (MongoDB)\n\n" + mongo +
        "\n## 3. Planillas de asistencia (CSV)\n\n" + archivos
    )
    ruta.write_text(texto, encoding="utf-8")
