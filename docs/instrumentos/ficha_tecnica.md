# Formato de ficha técnica de fuente

Versión 1.0, 17 de diciembre de 2026. Se diligencia una ficha por fuente. Las fichas de las tres fuentes simuladas se generan con `python -m diagnostico` y están en [docs/diagnostico/fichas_tecnicas.md](../diagnostico/fichas_tecnicas.md); el inventario campo por campo está en [inventario_campos.csv](../diagnostico/inventario_campos.csv).

| Atributo | Qué se anota |
|---|---|
| Fuente | Nombre, tecnología y versión (por ejemplo, PostgreSQL 17, base `inscripcion`) |
| Qué simula o representa | El proceso de la organización que produce los datos |
| Objetos y volumen | Tablas, colecciones o archivos, con el número de registros de cada uno a la fecha de corte |
| Qué es un registro | El grano: a qué corresponde una fila o un documento |
| Versiones o estructuras | Versiones del formulario, encabezados de cada archivo, separadores, codificación |
| Formato de fecha propio | Cómo escribe las fechas esta fuente |
| Periodo cubierto | Primera y última fecha con datos |
| Actualización | Frecuencia prevista y la observada en los datos |
| Identificador de la persona | Campo con el que se identifica al beneficiario y cómo se escribe |
| Relación con otras fuentes | Campos de cruce y proporción de registros que cruzan |
| Campos | Número de campos y su clasificación: personal identificable, sensible, interno o agregado publicable |
| Datos de menores o de salud | Si los tiene y en qué campos |
| Acceso | Usuario con el que se lee y sus permisos |
| Calidad (línea base) | Los seis indicadores de la Tabla 4 del plan |
| Responsable y fecha | Quién diligenció la ficha y cuándo |
