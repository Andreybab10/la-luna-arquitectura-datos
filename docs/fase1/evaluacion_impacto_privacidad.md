# Evaluación de impacto de privacidad (Fase 1)

Paso 8 de la Fase 1. Sigue el método del plan de protección de datos del ACA 1 (descripción del tratamiento, necesidad, riesgos y controles) y lo completa con lo que mostró el diagnóstico de las fuentes. Los datos son ficticios, pero la evaluación se hace como si fueran reales.

## Tratamiento

| Aspecto | Descripción |
|---|---|
| Finalidad | Medir la cobertura de los programas, encontrar a los beneficiarios sin seguimiento y producir indicadores para los financiadores |
| Titulares | Beneficiarios (adultos y menores), sus representantes y los promotores de campo |
| Fuentes | Sistema de inscripción (PostgreSQL), formularios de campo (MongoDB) y planillas de asistencia (CSV) |
| Dónde se guarda | En el equipo de cada integrante, dentro de volúmenes de Docker y de carpetas excluidas de Git. No hay nube |
| Quién accede | Los tres integrantes. Los procesos leen las bases con el usuario `lector` |
| Conservación | Los datos ficticios se borran al cerrar el proyecto. Con datos reales, Bronze se conservaría 12 meses |

## Inventario y clasificación

Las tres fuentes tienen 113 campos entre tablas, versiones de formulario y archivos. Todos están clasificados en [diagnostico/clasificacion_campos.csv](../../diagnostico/clasificacion_campos.csv) y el diagnóstico comprueba que no aparezca ningún campo nuevo sin clasificar (resultado actual: cero).

| Nivel | Campos | Ejemplos |
|---|---|---|
| Personal identificable | 22 | Documento, nombres, teléfono, dirección, fecha de nacimiento |
| Sensible | 14 | Mediciones y resultado del tamizaje, observaciones de la visita, marca de menor de edad |
| Interno | 77 | Programas, códigos de promotor, fechas de atención, autorizaciones |
| Agregado publicable | 0 | Solo existirá en Gold |

Ningún campo de las fuentes es publicable tal como está. Los campos personales y sensibles solo llegan a Gold como código seudónimo, rango o agregado ([inventario completo](../diagnostico/inventario_campos.csv)).

## Necesidad y proporcionalidad

- El nombre y el documento sirven para unir a la persona entre fuentes. Ningún indicador los usa, así que no pasan de Silver.
- La fecha de nacimiento se convierte en rango de edad. La dirección se reduce a municipio y barrio.
- Las observaciones de la visita no alimentan ningún indicador y no pasan de Silver.

## Lo que encontró el diagnóstico

| Hallazgo | Dato | Consecuencia |
|---|---|---|
| Teléfonos o documentos escritos en el texto libre de las visitas | 93 de 4.646 observaciones (2,0 %) | El texto libre se trata como dato sensible y no sale de Silver. En H4 se agrega una regla que lo marque |
| Datos de menores de edad | 476 de 1.230 filas de beneficiarios (38,7 %) y 2.322 registros de visitas a menores | Los indicadores de menores se publican siempre agregados y con supresión de grupos menores de cinco |
| `dbt debug` imprime la clave de cifrado del archivo privado | Se observó al verificar el proyecto dbt | `verificar-dbt` la enmascara; el README advierte no usar `dbt debug` directamente; se cambió la clave expuesta |
| La copia de referencia y el registro de errores tienen datos por persona | Archivos en `salidas/referencia/` | La carpeta está excluida de Git y de la imagen de Docker |
| Registros sin autorización | 416 registros con la autorización negativa, vacía o ausente | Se cuentan en el diagnóstico sin borrarlos. Desde H4, Silver los excluye |

## Riesgos y controles

| Riesgo | Probabilidad | Impacto | Control aplicado en la Fase 1 | Riesgo residual |
|---|---|---|---|---|
| Subir a Git un archivo con datos o claves | Media | Alto | `.gitignore` desde el primer commit; la evidencia del diagnóstico solo tiene agregados y formas de dato (por ejemplo, `9999999999`) | Bajo |
| Copiar el archivo con Bronze y Silver | Baja | Alto | `privado.duckdb` cifrado con AES-256; la verificación comprueba que no abre sin la clave | Bajo |
| Exponer la clave de cifrado en la terminal | Media | Alto | Enmascarado en `verificar-dbt`; claves generadas al azar por equipo | Bajo |
| Escribir en las bases desde un proceso de lectura | Baja | Medio | Usuario `lector` con permiso solo de consulta en PostgreSQL y MongoDB | Bajo |
| Acceso a las bases desde la red | Baja | Alto | Puertos publicados solo en `127.0.0.1` | Bajo |
| Reidentificar a una persona desde un indicador | Media | Alto | Gold sin identificadores y supresión de grupos menores de cinco (se implementa en H5) | Medio hasta H5 |
| Datos personales dentro del texto libre | Media | Medio | Observaciones clasificadas como sensibles; no pasan de Silver | Bajo |
| Identificar a un entrevistado | Baja | Medio | Código por entrevista, consentimiento guardado aparte, audio borrado tras la transcripción | Bajo |

El único riesgo residual medio depende de un control que se construye en H5. Hasta entonces no se publica ningún indicador por fuera del equipo.

## Aprobación

La evaluación queda para revisión de los otros dos integrantes en la solicitud de integración de H3. El plan la da por aprobada cuando los tres la revisan y no queda ningún riesgo residual alto.
