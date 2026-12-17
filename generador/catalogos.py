"""Valores fijos del caso La Luna: programas, talleres, territorio y dominios de los formularios."""
from datetime import date

INICIO_PERIODO = date(2026, 1, 1)
# El formulario de campo cambió de versión el 1 de julio de 2026 (campos renombrados y anidados).
CAMBIO_FORMULARIO = date(2026, 7, 1)

# Festivos de Colombia en 2026. Esos días no hay visitas, tamizajes ni talleres.
FESTIVOS = {
    date(2026, 1, 1), date(2026, 1, 12), date(2026, 3, 23), date(2026, 4, 2), date(2026, 4, 3),
    date(2026, 5, 1), date(2026, 5, 18), date(2026, 6, 8), date(2026, 6, 15), date(2026, 6, 29),
    date(2026, 7, 20), date(2026, 8, 7), date(2026, 8, 17), date(2026, 10, 12), date(2026, 11, 2),
    date(2026, 11, 16), date(2026, 12, 8), date(2026, 12, 25),
}

PROGRAMAS = [
    # id, código, nombre, línea, edad mínima, edad máxima, días promedio entre visitas (None: sin visitas)
    (1, "SAL01", "Salud y bienestar comunitario", "salud", 0, 120, 75),
    (2, "INF01", "Primera infancia", "primera infancia", 0, 5, 35),
    (3, "FOR01", "Formación para el trabajo", "formación", 16, 59, None),
    (4, "FAM01", "Familias en convivencia", "familia", 18, 120, 60),
    (5, "MAY01", "Adulto mayor activo", "salud", 60, 120, 80),
]

TALLERES = [
    # código, nombre, programa, día de la semana (0 = lunes)
    ("T01", "Hábitos de vida saludable", "SAL01", 1),
    ("T02", "Pautas de crianza", "INF01", 2),
    ("T03", "Emprendimiento y empleabilidad", "FOR01", 3),
    ("T04", "Convivencia y manejo de conflictos", "FAM01", 3),
    ("T05", "Actividad física para el adulto mayor", "MAY01", 4),
]

# Códigos DIVIPOLA del DANE: 11001 Bogotá, D. C.; 25754 Soacha (Cundinamarca).
BARRIOS = {
    "Norte": [
        ("Tibabuyes", "11001", "urbana"),
        ("El Rincón", "11001", "urbana"),
        ("Lisboa", "11001", "urbana"),
        ("Bilbao", "11001", "urbana"),
        ("La Gaitana", "11001", "urbana"),
        ("Verbenal", "11001", "urbana"),
        ("San Cristóbal Norte", "11001", "urbana"),
        ("El Codito", "11001", "urbana"),
    ],
    "Sur": [
        ("Lucero Alto", "11001", "urbana"),
        ("Jerusalén", "11001", "urbana"),
        ("Arborizadora Alta", "11001", "urbana"),
        ("Potosí", "11001", "urbana"),
        ("Bosa Centro", "11001", "urbana"),
        ("Quiba Alta", "11001", "rural"),
        ("Ciudadela Sucre", "25754", "urbana"),
        ("León XIII", "25754", "urbana"),
        ("Compartir", "25754", "urbana"),
        ("San Mateo", "25754", "urbana"),
        ("Altos de Cazucá", "25754", "urbana"),
        ("Fusungá", "25754", "rural"),
    ],
}

TIPOS_VIVIENDA = ["casa", "apartamento", "habitación", "vivienda improvisada"]

MOTIVOS_V1 = {"ingreso": "ingreso", "seguimiento": "seguimiento", "tamizaje": "tamizaje", "cierre": "cierre"}
# La versión 2 del formulario cambió el dominio: mayúsculas y "cierre" pasó a llamarse "EGRESO".
MOTIVOS_V2 = {"ingreso": "INGRESO", "seguimiento": "SEGUIMIENTO", "tamizaje": "TAMIZAJE", "cierre": "EGRESO"}

RESULTADO_V1 = {"normal": "normal", "alerta": "alerta", "remision": "remision"}
RESULTADO_V2 = {"normal": "sin_riesgo", "alerta": "riesgo", "remision": "remitido"}

OBSERVACIONES = [
    "Familia receptiva, se acuerda nueva visita.",
    "Se entregan recomendaciones de alimentación saludable.",
    "No se encontró a la persona en la vivienda; se deja razón con un vecino.",
    "Se orienta sobre la afiliación al régimen subsidiado de salud.",
    "Se refuerzan pautas de crianza y rutinas de sueño.",
    "Se identifica necesidad de apoyo psicosocial; se informa a coordinación.",
    "Hogar con condiciones de hacinamiento.",
    "Se verifica el carné de vacunación de los menores.",
    "Persona refiere dificultad para asistir a los talleres por horario laboral.",
    "Se acompaña la actualización de datos del hogar.",
    "",
]
# Una fracción pequeña de promotores escribe el teléfono en el texto libre para reagendar.
OBSERVACION_CON_TELEFONO = "Reagendar visita, llamar al {telefono}."

PREFIJOS_CC_ANTIGUA = ["39", "41", "51", "52", "79", "80"]
