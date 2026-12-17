# Revisión documental

Paso 2 de la Fase 1. Se revisaron normas y fuentes oficiales para fijar los campos, los dominios y las reglas de las fuentes simuladas. La tabla dice qué se tomó de cada documento y dónde quedó aplicado en el repositorio.

| Documento | Qué se tomó | Dónde se aplica |
|---|---|---|
| Ley 1581 de 2012, arts. 5, 6, 7 y 9 (Congreso de la República de Colombia, 2012) | Los datos de salud son sensibles y requieren autorización explícita; los datos de menores solo se tratan en su interés superior; toda autorización debe ser previa e informada | Campos `autoriza_tratamiento` y `autoriza_datos_sensibles`; error E9; clasificación de campos |
| Decreto 1377 de 2013 (Presidencia de la República de Colombia, 2013) | El responsable debe conservar prueba de la autorización | Campos `fecha_autorizacion` y `medio_autorizacion` en `beneficiarios` |
| Resolución 8430 de 1993, art. 11 (Ministerio de Salud, 1993) | Las entrevistas sobre procesos, sin datos sensibles de los participantes, son investigación sin riesgo | Consentimiento informado de las entrevistas |
| Resolución 3280 de 2018 (Ministerio de Salud y Protección Social, 2018) | En la valoración del adulto se miden peso, talla, IMC y tensión arterial. En menores de 18 años la clasificación nutricional usa los patrones de crecimiento de la OMS | Campos del formulario de tamizaje. Los tamizajes simulados son solo de adultos, porque la clasificación infantil necesita esos patrones y está fuera del alcance |
| Registro civil, tarjeta de identidad y cédula (Registraduría Nacional del Estado Civil, s. f.) | Los niños se identifican con registro civil hasta los 7 años, con tarjeta de identidad de los 7 a los 17 y con cédula desde los 18 | Dominio de `tipo_documento` y regla de coherencia entre tipo de documento y edad |
| Resolución 971 de 2021 (Unidad Administrativa Especial Migración Colombia, 2021) | El Permiso por Protección Temporal (PPT) es un documento de identificación de los migrantes venezolanos | `PPT` y `CE` dentro del dominio de `tipo_documento` |
| DIVIPOLA (Departamento Administrativo Nacional de Estadística, 2026) | Códigos 11001 (Bogotá, D. C.) y 25754 (Soacha) | `municipio_codigo` de los hogares |
| Calendario de festivos de Colombia para 2026 | 18 días festivos | Sin visitas, tamizajes ni talleres esos días |
| Wang y Strong (1996); Sebastian-Coleman (2013) | Dimensiones de calidad y su medición con indicadores | Seis indicadores de la línea base |

## Lo que la revisión no cubrió

El plan preveía revisar formatos tipo de visitas, tamizajes y asistencia usados por programas sociales. No se consiguió acceso a formatos reales de una organización, así que los campos de los formularios simulados se construyeron con la Resolución 3280 y con la experiencia del equipo. En las entrevistas se pedirá a cada informante que describa los campos de sus formatos, sin entregarlos (preguntas 2 y 3 del guion).

La regla que clasifica el resultado del tamizaje (normal, alerta o remisión según la tensión arterial y el IMC) es una simplificación para la simulación. No es un criterio clínico y no debe usarse fuera del proyecto.
