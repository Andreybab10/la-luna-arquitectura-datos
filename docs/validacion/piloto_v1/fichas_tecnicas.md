# Fichas técnicas de las fuentes

Corte del 2026-11-30. Conjunto sintético `s1-n100-c20261130`. Este archivo lo escribe `python -m diagnostico`; los números cambian si cambian la semilla o el tamaño.

Los porcentajes de calidad son la línea base antes de integrar: se calculan sobre los datos tal como están guardados en cada fuente. La trazabilidad es 0 % porque ninguna fuente registra lote ni fecha de carga; esas columnas se agregan al cargar Bronze (hito H3).

## 1. Sistema de inscripción (PostgreSQL)

| Atributo | Valor |
|---|---|
| Fuente | Sistema de inscripción en PostgreSQL 17, base `inscripcion` |
| Qué simula | La base relacional heredada donde la oficina registra hogares, personas e inscripciones |
| Objetos y volumen | `programas` 5, `promotores` 12, `hogares` 31, `beneficiarios` 102, `inscripciones` 129 |
| Qué es un registro | En `beneficiarios`, una persona; en `inscripciones`, una persona en un programa |
| Periodo | Personas registradas entre 2025-02-24 y 2026-10-09 |
| Actualización prevista | Continua: cada inscripción o novedad se registra el día en que ocurre |
| Identificador de la persona | `documento`, guardado como texto, y `beneficiario_id`, interno del sistema |
| Relación con otras fuentes | `documento` se cruza con el documento de los formularios y de las planillas; `promotores.codigo` con el promotor de los formularios; `programas` con el programa de las visitas y con el taller de las planillas |
| Campos | 44 campos clasificados: 8 personales identificables, 1 sensible, 35 internos |
| Menores de edad | 34 de 102 filas de beneficiarios |
| Acceso para el diagnóstico | Usuario `lector`, con permiso solo de consulta |
| Línea base de calidad | Beneficiarios: completitud 99,7 %; unicidad 98,0 %; validez 98,6 %; consistencia 100,0 %; exactitud 83,0 %; trazabilidad 0,0 % |

## 2. Formularios de campo (MongoDB)

| Atributo | Valor |
|---|---|
| Fuente | Formularios de campo en MongoDB 8.0, base `la_luna_campo` |
| Qué simula | Los formularios que los promotores llenan en el celular durante las visitas |
| Objetos y volumen | `visitas_domiciliarias` 390, `tamizajes_salud` 99 |
| Qué es un registro | Un documento JSON por visita o por tamizaje |
| Versiones del formulario | Versión 1 hasta el 30 de junio de 2026 y versión 2 desde el 1 de julio (215 y 274 registros entre las dos colecciones). La versión 2 anida el documento y el nombre, renombra la fecha y cambia el dominio del motivo y del resultado |
| Formato de fecha propio | Versión 1: dd/mm/aaaa. Versión 2: aaaa-mm-dd |
| Periodo | Visitas entre 2026-01-02 y 2026-11-30; tamizajes entre 2026-01-13 y 2026-11-26 |
| Actualización prevista | Diaria en días hábiles. Hay capturas en 11 meses distintos |
| Identificador de la persona | `documento` (v1) o `beneficiario.documento` (v2), escrito por el promotor |
| Relación con otras fuentes | Cruzan con el sistema de inscripción 382 de 390 visitas y 94 de 99 tamizajes, después de dejar solo los dígitos del documento |
| Campos | 58 campos clasificados: 10 personales identificables, 13 sensibles, 35 internos |
| Datos sensibles | Mediciones y resultado de los tamizajes; texto libre de las observaciones. 5 observaciones contienen un número de teléfono o de documento |
| Acceso para el diagnóstico | Usuario `lector`, con rol de solo lectura sobre `la_luna_campo` |
| Línea base de calidad | Visitas: completitud 99,2 %; unicidad 98,0 %; validez 96,0 %; consistencia 82,2 %; exactitud 59,7 %; trazabilidad 0,0 %<br>Tamizajes: completitud 98,8 %; unicidad 98,0 %; validez 97,3 %; consistencia 86,2 %; exactitud 62,9 %; trazabilidad 0,0 % |

## 3. Planillas de asistencia (CSV)

| Atributo | Valor |
|---|---|
| Fuente | Planillas de asistencia a talleres en archivos CSV, uno por sede |
| Qué simula | La planilla que cada sede exporta de su hoja de cálculo y envía a la oficina |
| Objetos y volumen | `asistencia_norte.csv` 179 filas; `asistencia_sur.csv` 215 filas |
| Qué es un registro | La asistencia de una persona a una sesión de un taller |
| Estructura de cada sede | Norte: separador `,`, fin de línea LF, 6 columnas, fecha aaaa-mm-dd, taller como código. Sur: separador `;`, fin de línea CRLF (Windows), con marca BOM, 5 columnas, fecha dd/mm/aaaa, taller como nombre |
| Periodo | Sesiones entre 2026-02-03 y 2026-11-27 |
| Actualización prevista | Mensual: cada sede envía su archivo completo y reemplaza el anterior |
| Identificador de la persona | `documento` en Norte y `Cedula` en Sur |
| Relación con otras fuentes | Cruzan con el sistema de inscripción 371 de 394 filas; 15 filas son de personas de la comunidad que no están inscritas |
| Campos | 11 campos clasificados: 4 personales identificables, 7 internos |
| Acceso para el diagnóstico | Lectura de los archivos; el contenedor no los modifica |
| Línea base de calidad | Asistencia: completitud 98,8 %; unicidad 97,2 %; validez 93,1 %; consistencia 87,1 %; exactitud 58,0 %; trazabilidad 0,0 % |
