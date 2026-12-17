# Bitácora de decisiones del Grupo J

Registro de las decisiones técnicas y metodológicas, como lo pide la sección 7.5.6 del plan (ACA 1). Cada entrada dice qué se decidió, qué otras opciones había y por qué se eligió esa.

## Noviembre de 2026 · Arquitectura (H1)

La arquitectura del plan se entregó en el ACA 1: fuentes simuladas en PostgreSQL, MongoDB y CSV; ingesta con Python; capas Bronze, Silver y Gold en DuckDB; transformación con dbt Core 1.x; todo dentro de Docker, sin nube. La retroalimentación del docente (calificación 4,1) destacó la arquitectura y no pidió cambios en ella. Sus observaciones se refieren a los instrumentos de recolección, su validación, los anexos y la forma del documento. Con eso se da por cumplido H1 y la arquitectura se mantiene igual.

## 17 de diciembre de 2026 · Alcance del ACA 2

El ACA 2 cubre las semanas 1 a 4 del cronograma: entorno Docker, proyecto dbt inicial, fuentes simuladas, fichas técnicas, perfilado, evaluación de impacto de privacidad y documento de diagnóstico (hitos H1 y H2). La carga a Bronze es de la semana 5 (H3) y no se adelanta. H2 estaba previsto para el 11 de diciembre y se cerró el 17; la semana 6 tiene carga reducida y absorbe el corrimiento sin mover H3.

## 17 de diciembre de 2026 · Entorno Docker

- Versiones fijas: PostgreSQL 17.7, MongoDB 8.0.16, Python 3.12.16, dbt-core 1.12.7, dbt-duckdb 1.11.1 y DuckDB 2.0.0. Las tres últimas son las de la prueba técnica de noviembre. `requirements.txt` congela además todas las dependencias indirectas.
- Cada base tiene dos usuarios: `fundacion`, que escribe y simula los sistemas de la Fundación, y `lector`, que solo consulta. El diagnóstico usa `lector`, y la ingesta lo usará desde H3.
- Los puertos se publican solo en `127.0.0.1` y las claves viven en `.env`. `scripts/crear_env.py` genera claves aleatorias para que nadie reutilice contraseñas personales.
- El usuario `lector` de PostgreSQL se crea con un archivo `.sql` que lee la clave con `\getenv`. La primera versión usaba un script `.sh` y falló en macOS con "bad interpreter: Permission denied", por los permisos de los archivos compartidos con Docker. El `.sql` no depende de permisos de ejecución, así que también funciona en Windows.

## 17 de diciembre de 2026 · Generador de las fuentes simuladas

- Tamaño: 1.200 beneficiarios, semilla 20261130 y fecha de corte 30 de noviembre de 2026. Con 1.200 personas cada programa y cada sede tienen casos suficientes para medir, y el proceso completo tarda menos de diez segundos. Los tres valores se pueden cambiar en `.env`.
- El generador crea primero el mundo correcto, es decir, lo que la Fundación habría registrado sin errores, y lo guarda como copia de referencia. Después siembra los errores de la Tabla 3 del ACA 1 y anota cada uno en un registro (fuente, registro, campo, valor antes y después). Así se puede medir la exactitud y comprobar si el diagnóstico encuentra lo sembrado.
- Cada fuente conserva su propio formato: el formulario versión 1 escribe fechas dd/mm/aaaa, la versión 2 aaaa-mm-dd, la sede Norte exporta con coma desde Google Sheets y la sede Sur con punto y coma desde Excel. Esos formatos no cuentan como errores. Error es una fecha escrita en un formato distinto al de su fuente.
- La copia de referencia y el registro de errores quedan en `salidas/`, fuera de Git, porque tienen datos ficticios por persona.

## 17 de diciembre de 2026 · Prueba piloto del generador y del diagnóstico

La retroalimentación del ACA 1 pidió una prueba piloto del esquema de generación. Se hizo en dos rondas con 100 beneficiarios y una corrida completa con 1.200. El detalle está en [validacion/prueba_piloto.md](validacion/prueba_piloto.md). En resumen:

- Primera ronda (generador 1.0): cuatro fallas del generador (visitas de cierre después del retiro, un tamizaje a una persona de 17 años, demasiados asistentes no inscritos y visitas en festivos) y tres del diagnóstico (una verificación de clasificación mal hecha, errores heredados por las copias que no se anotaban y ningún caso para probar las reglas de rango).
- Ajustes (generador 1.1): se corrigieron las siete y se agregó al catálogo el error E10, valor fuera de rango o en otra unidad. La segunda ronda cumplió las 17 reglas de coherencia.
- Corrida completa (generador 1.2): con 1.200 personas aparecieron dos casos raros que el piloto pequeño no mostró (35 bebés inscritos antes de nacer y una talla de 130 cm). Se corrigieron y la corrida cumple las 18 reglas.

E10 es un cambio al catálogo aprobado. Se justifica porque el paso 7 de la Fase 1 pide perfilar "valores fuera de dominio" y, sin casos sembrados, no había forma de saber si esas reglas funcionan.

## 17 de diciembre de 2026 · Reglas del diagnóstico

- Se mide el dato tal como está guardado. Para saber que dos registros son de la misma persona, el documento se normaliza en memoria (solo dígitos), sin modificar las fuentes. Ejemplo: la consistencia compara el nombre escrito en la visita con el escrito en la inscripción, letra por letra, pero el cruce entre ambos registros se hace con el documento normalizado.
- El formato de fecha esperado de cada fuente y versión es el más frecuente en sus registros.
- La validez se calcula sobre los valores no vacíos; los vacíos cuentan en la completitud.
- Un registro es exacto si es idéntico a su copia de referencia. Las copias duplicadas no tienen referencia y no entran en ese cálculo.
- La trazabilidad es 0 % en todas las fuentes porque ninguna guarda lote ni fecha de carga. Esas columnas se agregan en Bronze.

## 17 de diciembre de 2026 · Proyecto dbt inicial

- Bronze no tiene modelos dbt: lo cargan los scripts de ingesta y dbt lo declarará como `source` en H3. Silver queda en `privado.duckdb` (cifrado) y Gold en `gold.duckdb`.
- Macros base: `seudonimizar` (normaliza el documento antes del SHA-256 con sal) y `generate_schema_name` (evita que Gold quede en `main_gold`).
- `dbt debug` imprime en pantalla la clave de cifrado del archivo privado. El script `verificar-dbt` la enmascara y el README advierte no usar `dbt debug` directamente. La clave local que quedó expuesta durante la prueba se cambió y el archivo privado se volvió a crear.
- `dbt debug` exige git, así que la imagen lo incluye; `dbt deps` también lo necesitará.

## 17 de diciembre de 2026 · Entrevistas e instrumentos

Las entrevistas a informantes externos (paso 3 de la Fase 1) no se han hecho. El docente pidió validar el guion antes de aplicarlo, así que primero va a juicio de expertos con el formato de [instrumentos/juicio_expertos.md](instrumentos/juicio_expertos.md). Mientras tanto, el catálogo de errores se basa en la revisión documental. Si las entrevistas muestran errores o reglas que faltan, se ajusta el generador y los datos se regeneran en segundos con la misma semilla.

## 17 de diciembre de 2026 · Presupuesto y documento

- El presupuesto del ACA 1 tenía $300.000 en transporte para visitas a la Fundación y $360.000 en refrigerios con su equipo. Como la Fundación es ficticia, esos $660.000 se reasignan a las sesiones con los cuatro a seis informantes externos: $300.000 para transporte a seis entrevistas y $360.000 para refrigerios en esas mismas sesiones. El total no cambia.
- El ACA 2 se entrega como un informe de avance aparte. Las observaciones de forma sobre el documento del ACA 1 (portada, numeración, referencias APA, erratas) se aplican en ese informe y en la integración del documento final (semana 14).

## Pendiente de revisión del equipo

La evaluación de impacto de privacidad, la clasificación de campos y el guion quedan para revisión de los otros dos integrantes en la solicitud de integración de H3, como pide el plan de protección de datos para aprobar la evaluación.
