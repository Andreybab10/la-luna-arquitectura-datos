# Preguntas de negocio e indicadores

Paso 1 de la Fase 1. Define qué debe responder la capa Gold, para que el diagnóstico revise si las fuentes tienen los datos necesarios. Las tres preguntas vienen de la sección 7.5.1 del plan.

## Definiciones comunes

- **Persona atendida:** beneficiario con al menos una atención en el periodo. Una atención es una visita domiciliaria, un tamizaje o una asistencia a taller.
- **Misma persona:** registros con el mismo documento después de normalizarlo (solo dígitos). En H4 se agrega la unificación por nombre y fecha de nacimiento para los registros sin documento.
- **Periodo:** año 2026 hasta la fecha de corte (30 de noviembre de 2026 en el conjunto actual).
- **Programas con visita domiciliaria:** SAL01, INF01, FAM01 y MAY01. FOR01 (Formación para el trabajo) solo tiene talleres.

## P1. ¿A cuántas personas atiende cada programa en cada territorio?

| Elemento | Definición |
|---|---|
| Indicador | Personas atendidas, y cobertura = personas atendidas ÷ personas con inscripción activa × 100 |
| Desagregación | Programa, municipio (DIVIPOLA), barrio o vereda, sede y mes |
| Datos que necesita | Inscripciones y programas (PostgreSQL), visitas y tamizajes (MongoDB), asistencia (CSV), barrio y municipio del hogar (PostgreSQL) |
| Tabla en Gold | `mart_cobertura_programas` |
| Riesgo que mostró el diagnóstico | Contar documentos tal como están escritos da 2.270 personas cuando la referencia tiene 1.346. Normalizar el documento da 1.343 |
| Decisión pendiente | Si la cobertura por territorio usa el barrio del hogar o el barrio donde ocurrió la visita: difieren en las discrepancias E8 |

## P2. ¿Qué beneficiarios llevan más de 90 días sin visita?

| Elemento | Definición |
|---|---|
| Indicador | Beneficiarios con inscripción activa en un programa con visita, inscritos hace más de 90 días, cuya última visita fue hace más de 90 días o que no tienen visitas |
| Desagregación | Promotor, sede, barrio y programa |
| Datos que necesita | Inscripciones (PostgreSQL) y visitas con fecha interpretable (MongoDB) |
| Tabla en Gold | `mart_seguimiento_pendiente`, con conteos. La lista con nombres para el promotor sale de Silver, con acceso restringido |
| Riesgo que mostró el diagnóstico | Con los datos tal como están, la lista tendría 236 personas; según la referencia son 75. Las 161 restantes son falsas alarmas por documentos con puntos y fechas en otro formato |
| Decisión pendiente | El plazo de 90 días se confirma en las entrevistas (pregunta 14 del guion) |

## P3. ¿Qué tan confiables son los datos y cuánto mejoran al integrarlos?

| Elemento | Definición |
|---|---|
| Indicador | Los seis indicadores de la Tabla 4 del plan: completitud, unicidad, validez, consistencia, exactitud y trazabilidad, con sus metas |
| Desagregación | Fuente, conjunto (beneficiarios, visitas, tamizajes, asistencia) y capa (fuente o Bronze, Silver, Gold) |
| Datos que necesita | Todos los campos obligatorios y con regla, la copia de referencia del generador y las columnas de control de Bronze |
| Tabla en Gold | `mart_calidad_datos` |
| Línea base | [docs/diagnostico/linea_base.csv](../diagnostico/linea_base.csv): todos los conjuntos cumplen la meta de completitud y ninguno la de unicidad, exactitud o trazabilidad. En consistencia y validez solo la cumple el sistema de inscripción |

## Supresión de grupos pequeños

Todo conteo de P1 y P2 menor que cinco se publica vacío, como fija el plan de protección de datos, para que un indicador por barrio no permita reconocer a una persona.
