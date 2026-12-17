"""Convierte el mundo correcto en registros con la forma de cada fuente.

Lo que sale de aquí, antes de sembrar errores, es la copia de referencia.
El formato de fecha propio de cada fuente no es un error: es como esa fuente escribe las fechas.
"""
from datetime import date

from . import catalogos as cat
from .entidades import Mundo

FORMATO_FECHA = {"dmy": "%d/%m/%Y", "ymd": "%Y-%m-%d", "mdy": "%m-%d-%Y"}

# Formato propio de cada fuente y versión.
FECHA_PROPIA = {
    ("mongo", 1): "dmy",
    ("mongo", 2): "ymd",
    ("csv", "asistencia_norte.csv"): "ymd",
    ("csv", "asistencia_sur.csv"): "dmy",
}

ENCABEZADOS = {
    "asistencia_norte.csv": ["fecha", "sede", "codigo_taller", "documento", "nombre_asistente", "autoriza_datos"],
    "asistencia_sur.csv": ["Fecha", "Taller", "Cedula", "Nombre y apellidos", "Autoriza tratamiento"],
}


def fecha_texto(d: date, formato: str) -> str:
    return d.strftime(FORMATO_FECHA[formato])


def version(d: date) -> int:
    return 1 if d < cat.CAMBIO_FORMULARIO else 2


def postgres(m: Mundo) -> dict[str, list[dict]]:
    return {
        "programas": [dict(r) for r in m.programas],
        "promotores": [dict(r) for r in m.promotores],
        "hogares": [dict(r) for r in m.hogares],
        "beneficiarios": [dict(r) for r in m.beneficiarios],
        "inscripciones": [dict(r) for r in m.inscripciones],
    }


def _visita(v: dict) -> dict:
    if version(v["fecha"]) == 1:
        return {
            "_id": v["uid"], "formulario": "visita_domiciliaria", "version": 1,
            "documento": v["documento"], "nombre_beneficiario": v["nombre"], "promotor": v["promotor"],
            "programa": v["programa_nombre"], "fecha": fecha_texto(v["fecha"], "dmy"), "barrio": v["barrio"],
            "telefono": v["telefono"], "duracion_min": v["duracion"], "motivo": cat.MOTIVOS_V1[v["motivo"]],
            "observaciones": v["observaciones"], "autoriza_tratamiento": v["autoriza"],
        }
    return {
        "_id": v["uid"], "formulario": "visita_domiciliaria", "version": 2,
        "beneficiario": {"documento": v["documento"], "nombre_completo": v["nombre"]},
        "promotor_codigo": v["promotor"], "programa_codigo": v["programa_codigo"],
        "fecha_visita": fecha_texto(v["fecha"], "ymd"),
        "ubicacion": {"barrio": v["barrio"], "municipio": v["municipio"]},
        "contacto": {"telefono": v["telefono"]}, "duracion_minutos": v["duracion"],
        "tipo_visita": cat.MOTIVOS_V2[v["motivo"]], "observaciones": v["observaciones"],
        "consentimiento": {"tratamiento_datos": v["autoriza"]},
        "enviado_en": v["enviado_en"].strftime("%Y-%m-%dT%H:%M:00-05:00"),
    }


def _tamizaje(t: dict) -> dict:
    if version(t["fecha"]) == 1:
        return {
            "_id": t["uid"], "formulario": "tamizaje_salud", "version": 1,
            "documento": t["documento"], "nombre": t["nombre"], "promotor": t["promotor"],
            "fecha": fecha_texto(t["fecha"], "dmy"), "peso_kg": t["peso"], "talla_cm": t["talla"], "imc": t["imc"],
            "tension_arterial": f"{t['sistolica']}/{t['diastolica']}", "resultado": cat.RESULTADO_V1[t["resultado"]],
            "autoriza_datos_sensibles": t["autoriza"],
        }
    return {
        "_id": t["uid"], "formulario": "tamizaje_salud", "version": 2,
        "beneficiario": {"documento": t["documento"], "nombre_completo": t["nombre"]},
        "promotor_codigo": t["promotor"], "fecha_tamizaje": fecha_texto(t["fecha"], "ymd"),
        "mediciones": {"peso_kg": t["peso"], "talla_cm": t["talla"], "imc": t["imc"],
                       "presion_sistolica": t["sistolica"], "presion_diastolica": t["diastolica"]},
        "clasificacion": cat.RESULTADO_V2[t["resultado"]], "consentimiento": {"datos_sensibles": t["autoriza"]},
        "enviado_en": t["enviado_en"].strftime("%Y-%m-%dT%H:%M:00-05:00"),
    }


def mongo(m: Mundo) -> dict[str, list[dict]]:
    return {
        "visitas_domiciliarias": [_visita(v) for v in m.visitas],
        "tamizajes_salud": [_tamizaje(t) for t in m.tamizajes],
    }


def csv(m: Mundo) -> dict[str, list[dict]]:
    """La sede Norte exporta desde Google Sheets y la sede Sur desde Excel, cada una con sus columnas."""
    archivos: dict[str, list[dict]] = {"asistencia_norte.csv": [], "asistencia_sur.csv": []}
    for a in m.asistencias:
        if a["sede"] == "Norte":
            archivos["asistencia_norte.csv"].append({
                "_uid": a["uid"], "fecha": fecha_texto(a["fecha"], "ymd"), "sede": "Norte",
                "codigo_taller": a["taller_codigo"], "documento": a["documento"],
                "nombre_asistente": a["nombre"], "autoriza_datos": "SI" if a["autoriza"] else "NO",
            })
        else:
            archivos["asistencia_sur.csv"].append({
                "_uid": a["uid"], "Fecha": fecha_texto(a["fecha"], "dmy"), "Taller": a["taller_nombre"],
                "Cedula": a["documento"], "Nombre y apellidos": a["nombre"],
                "Autoriza tratamiento": "S" if a["autoriza"] else "N",
            })
    return archivos
