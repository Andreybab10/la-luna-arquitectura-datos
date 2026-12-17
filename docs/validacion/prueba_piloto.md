# Prueba piloto del esquema de generación y del protocolo de diagnóstico

Responde a la observación del ACA 1 que pidió validar los instrumentos antes de generar los datos definitivos. Se probaron dos instrumentos: el generador de datos sintéticos (el esquema de las tres fuentes y el catálogo de errores) y el protocolo de diagnóstico (las consultas de perfilado y la clasificación de campos). La validación del guion de entrevista es distinta y se hace por juicio de expertos ([formato](../instrumentos/juicio_expertos.md)).

## Procedimiento

1. Generar un conjunto pequeño: 100 beneficiarios, semilla 1, corte 30 de noviembre de 2026.
2. Revisar el mundo correcto con 16 reglas de coherencia automáticas (`generador/verificar.py`). Una regla que falla indica un error que nadie sembró y que el diagnóstico confundiría con los del catálogo.
3. Revisar a mano una muestra de cada fuente: un documento de cada versión del formulario, las primeras filas de cada CSV y las primeras filas de `beneficiarios`.
4. Ejecutar el diagnóstico sobre ese conjunto y comparar lo detectado con el registro de errores sembrados.
5. Corregir, repetir con los mismos parámetros y, al final, ejecutar la corrida completa con 1.200 beneficiarios.

La evidencia de cada ronda está en `piloto_v0/` y `piloto_v1/`, con el mismo formato que `docs/diagnostico/`.

## Ronda 1 (generador 1.0)

Cumplieron 13 de las 16 reglas.

| Hallazgo | Cómo se encontró | Causa | Ajuste |
|---|---|---|---|
| 4 de 385 visitas de cierre quedaron después de la fecha de retiro | Regla de vigencia de la inscripción | Si el retiro caía en fin de semana, la visita se corría al lunes siguiente | La visita de cierre se hace el último día hábil antes del retiro |
| 1 de 81 tamizajes se le hizo a una persona de 17 años | Regla de tamizajes solo a mayores de edad | La edad se calculaba a la fecha de corte y no a la del tamizaje | Se tamiza desde el día en que la persona cumple 18 años |
| Los asistentes no inscritos fueron el 11,7 % de la asistencia | Regla de proporción esperada (1 % a 10 %) | La probabilidad era fija por sesión y no dependía de cuántas personas asistían | Unos cuatro no inscritos por cada cien asistentes inscritos |
| Una visita registrada el 1 de enero | Revisión manual de la muestra | Solo se excluían sábados y domingos | Se excluyen los 18 festivos de Colombia en 2026 para visitas, tamizajes y talleres |
| El diagnóstico reportó 11 campos sin clasificar | Revisión de `diagnostico.json` | La verificación contaba como archivo la prueba de lectura conjunta de los CSV | Solo se revisan las columnas de los archivos `.csv` |
| Registros marcados con un error que no aparecía en el registro de siembra | Tabla de detección | Las copias duplicadas repiten los errores del original y el registro no los anotaba | Cada copia hereda en el registro los errores de su original |
| Las reglas de rango y de dominio no encontraron ningún caso | Validez por campo: 100 % en todos los campos con rango | El catálogo de la Tabla 3 no tiene valores fuera de rango | Nuevo error E10: talla anotada en metros o duración con un cero de más |

## Ronda 2 (generador 1.1)

La primera repetición mostró una desviación en la regla de tasas: E1 quedó en 13,9 % en la sede Sur cuando la tasa configurada es 15 %. La siembra elegía filas cuyo documento ya estaba vacío por E4. Se cambió para elegir solo entre los registros donde el error es posible. La siguiente repetición cumplió las 17 reglas (se agregó una para tamizajes y talleres en días hábiles) y dos ejecuciones seguidas dieron la misma huella SHA-256 de las fuentes.

En el diagnóstico, las reglas encontraron todos los errores sembrados de E1, E3, E4, E5, E8, E9 y E10. La única detección incompleta fue E2 (nombre distinto): un nombre solo se puede comparar si el documento cruza con el sistema de inscripción, así que los asistentes no inscritos y los registros sin documento quedan sin revisar. Las 14 marcas de nombre sin siembra son registros de personas cuyo nombre estaba alterado del lado del sistema de inscripción: el error existe, pero está en la otra fuente.

## Corrida completa (generador 1.2)

Con 1.200 beneficiarios fallaron dos reglas que con 100 se cumplían:

| Hallazgo | Causa | Ajuste |
|---|---|---|
| 35 inscripciones con la edad fuera del rango del programa (24 en Primera infancia y 11 en Salud) | Bebés nacidos después del registro de su hogar quedaban registrados e inscritos antes de nacer | Nadie se registra antes de nacer; un bebé tiene al menos 75 días a la fecha de corte. Se agregó la regla 18 |
| Un tamizaje con talla de 130 cm | La talla salía de una distribución normal sin límites; 130 cm está a 3,4 desviaciones de la media | La talla se acota entre 140 y 195 cm |

Después de los ajustes, la corrida completa cumple las 18 reglas, y dos ejecuciones seguidas producen los mismos 14 archivos de evidencia, byte por byte.

A esta escala, las reglas del diagnóstico dejan pasar algunos casos, todos con una causa identificada:

| Error | No detectados | Causa |
|---|---|---|
| E3 duplicado | 12 de 291 | La copia no tiene documento (7) o fecha (5), que son parte de la llave con la que se buscan los duplicados |
| E8 barrio o teléfono distinto | 20 de 309 | El documento de la persona está vacío en el sistema de inscripción (11), la visita no tiene documento (4), o el dato de comparación está vacío en inscripción (5) |
| E10 fuera de rango | 7 de 121 | Una duración de 20 minutos anotada como 200 sigue dentro del rango aceptado (5 a 240 minutos) |
| E2 nombre distinto | 128 de 1.261 | Los 62 sembrados en inscripción solo se ven desde otra fuente. De los 66 restantes, 22 son asistentes no inscritos, 21 son de personas sin documento en inscripción, 19 no tienen documento y en 4 el nombre quedó alterado igual en las dos fuentes |

Estas cifras muestran el límite de cada técnica: un campo vacío impide la comparación que detectaría otro error, y una regla de rango no ve los valores equivocados que caen dentro del rango.

## Qué enseñó la prueba

Un conjunto de 100 personas sirvió para encontrar los errores de lógica del generador. Los casos raros solo aparecieron con 1.200. Por eso las reglas de coherencia corren en cada generación y no solo durante el piloto: si alguien cambia el generador, la terminal avisa qué regla dejó de cumplirse.

La prueba valida el esquema técnico. No dice si los errores del catálogo y sus tasas se parecen a los de una fundación real; eso queda para las entrevistas con informantes externos, una vez validado el guion.
