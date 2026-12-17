# La Luna · arquitectura de datos

Proyecto II del Grupo J, Especialización en Analítica de Datos de la CUN.

Este repositorio construye, paso a paso, la solución descrita en el plan de implementación (ACA 1): tres fuentes simuladas de la Fundación La Luna (PostgreSQL, MongoDB y archivos CSV) que se integran en una arquitectura Bronze, Silver y Gold con DuckDB y dbt Core. La Fundación es un caso de estudio y todos los datos son ficticios.

## Estado

| Hito | Fecha prevista | Estado |
|---|---|---|
| H1 Arquitectura aprobada | 27 nov 2026 | Cumplido. La arquitectura del ACA 1 se mantiene sin cambios ([diagramas](docs/arquitectura/)) |
| H2 Diagnóstico y privacidad | 11 dic 2026 | Cumplido el 17 dic 2026 ([evidencia](docs/diagnostico/)) |
| H3 Bronze poblado | 18 dic 2026 | Siguiente |
| H4 a H7 | ene y feb 2027 | Pendientes |

Lo que hay hoy corresponde a las semanas 1 a 4 del cronograma: el entorno Docker, el generador de las fuentes simuladas, el diagnóstico de esas fuentes y el proyecto dbt inicial. La [bitácora](docs/bitacora.md) explica cada decisión.

## Docker en cinco minutos

Docker permite que todo el equipo use exactamente los mismos programas, en las mismas versiones, sin instalarlos uno por uno. Hay cinco palabras que conviene conocer:

- Una **imagen** es un paquete con un programa ya instalado y configurado. Aquí usamos tres: PostgreSQL 17.7, MongoDB 8.0.16 y una imagen propia con Python, Faker, DuckDB y dbt. La imagen propia se arma con las instrucciones del `Dockerfile`.
- Un **contenedor** es una imagen en ejecución. Se puede apagar y volver a crear sin perder nada importante, porque los datos no viven dentro de él.
- Un **volumen** es la carpeta donde Docker guarda los datos de las bases. Sobrevive cuando el contenedor se apaga o se borra.
- **Compose** lee el archivo `compose.yaml`, que describe los tres servicios del proyecto y cómo se conectan entre sí, y los levanta con un solo comando.
- El archivo **`.env`** guarda las contraseñas y claves de tu equipo. Compose lo lee al arrancar. Nunca se sube a Git.

En este proyecto, `postgres` y `mongo` quedan encendidos en segundo plano, como dos servidores. El servicio `pipeline` no queda encendido: se ejecuta, hace su trabajo y se apaga.

## Instalación

Solo necesitas [Docker Desktop](https://docs.docker.com/desktop/) (en Linux sirve Docker Engine con el complemento Compose) y Git. No hay que instalar Python, PostgreSQL ni MongoDB.

1. Abre Docker Desktop y espera a que diga que está en marcha. En una terminal, `docker compose version` debe responder con un número de versión.
2. Clona el repositorio y entra a la carpeta:

   ```sh
   git clone https://github.com/Andreybab10/la-luna-arquitectura-datos.git
   cd la-luna-arquitectura-datos
   ```

3. Crea tu archivo `.env` con claves aleatorias. En Mac, o en Windows desde PowerShell, el comando usa Docker y no necesita Python:

   ```sh
   docker run --rm -v "${PWD}:/w" -w /w python:3.12.16-slim python scripts/crear_env.py
   ```

   En Linux usa `python3 scripts/crear_env.py`, para que el archivo quede a tu nombre y no a nombre de root. El script no reemplaza un `.env` que ya exista.

## Uso

Dos comandos reproducen toda la Fase 1:

```sh
docker compose up -d
docker compose run --rm pipeline
```

El primero levanta PostgreSQL y MongoDB. La primera vez descarga las imágenes y tarda unos minutos. El segundo construye la imagen de trabajo y ejecuta, en orden:

1. El generador, que crea 1.200 beneficiarios ficticios, siembra los errores del catálogo y carga las tres fuentes.
2. El diagnóstico, que lee las fuentes con un usuario de solo lectura, mide la calidad y escribe la evidencia en `docs/diagnostico/`.
3. La verificación de dbt, que comprueba la conexión, el cifrado del archivo privado y la macro de seudonimización.

Al final la terminal muestra la tabla de la línea base de calidad. Si repites el comando, los archivos de `docs/diagnostico/` quedan idénticos: con la misma semilla se obtienen los mismos datos. Para comprobarlo, `git status` no debe mostrar cambios.

Partes sueltas, para cuando se trabaja en una sola:

```sh
docker compose run --rm pipeline generar --beneficiarios 100 --semilla 1   # conjunto pequeño de prueba
docker compose run --rm pipeline diagnosticar
docker compose run --rm pipeline verificar-dbt
docker compose run --rm pipeline bash                                     # terminal dentro del contenedor
```

### Qué queda en cada carpeta

| Carpeta | Contenido | ¿Va a Git? |
|---|---|---|
| `docs/diagnostico/` | Línea base, fichas técnicas, inventario de campos y gráficos. Solo agregados | Sí |
| `fuentes/csv/` | Las planillas de asistencia de las dos sedes | No |
| `salidas/referencia/` | Copia correcta de cada registro y registro de errores sembrados | No |
| Volúmenes `pg_datos` y `mongo_datos` | Las bases fuente | No (viven en Docker) |
| Volumen `almacen` | `privado.duckdb` (cifrado) y `gold.duckdb` | No (vive en Docker) |

Los archivos que no van a Git tienen datos ficticios a nivel de persona. Aunque sean inventados, se manejan como si fueran reales.

### Mirar las bases desde tu equipo

Los puertos se publican solo en tu equipo (`127.0.0.1`), con el usuario `lector`, que únicamente puede consultar:

- PostgreSQL: `localhost:5432`, base `inscripcion`, contraseña `PG_CLAVE_LECTOR` de tu `.env`. Sirve DBeaver o pgAdmin.
- MongoDB: `mongodb://lector:<MONGO_CLAVE_LECTOR>@localhost:27017/la_luna_campo?authSource=la_luna_campo`. Sirve MongoDB Compass.

Si ya tienes otro PostgreSQL o MongoDB en esos puertos, cambia `PG_PUERTO` o `MONGO_PUERTO` en el `.env`.

## Apagar, retomar y empezar de cero

```sh
docker compose stop        # apaga las bases; los datos quedan
docker compose start       # las vuelve a encender
docker compose down        # borra los contenedores; los datos siguen en los volúmenes
docker compose ps          # estado: postgres y mongo deben decir "healthy"
docker compose logs mongo  # mensajes de un servicio
```

`docker compose down -v` borra también los volúmenes: las dos bases fuente y los archivos DuckDB. Los datos ficticios se regeneran con `docker compose run --rm pipeline`, pero avisa al equipo antes de usarlo. Hay un caso en que sí hace falta: si cambias `PG_CLAVE_LECTOR` o `MONGO_CLAVE_LECTOR` después del primer arranque, el usuario `lector` conserva la clave vieja, porque las bases solo leen esas claves cuando se crean.

## Estructura

```text
compose.yaml, Dockerfile     entorno reproducible
.env.example                 plantilla del .env
generador/                   Python + Faker: mundo correcto, catálogo de errores y carga de las fuentes
fuentes/                     esquema de PostgreSQL y usuarios de solo lectura
diagnostico/                 perfilado con DuckDB, clasificación de campos, fichas y gráficos
dbt_la_luna/                 proyecto dbt: perfil, capas y macros base (los modelos llegan desde H3)
scripts/                     punto de entrada del contenedor y utilidades
docs/                        bitácora, arquitectura, instrumentos, privacidad, validación y entregas
```

## Cómo trabajamos con Git

- `main` tiene siempre una versión que funciona con los dos comandos de arriba.
- Cada tarea va en su propia rama (`h3/ingesta-postgres`, por ejemplo) y entra a `main` con una solicitud de integración que revisa otro integrante.
- Antes de pedir la revisión, ejecuta `docker compose run --rm pipeline` y confirma que `git status` no muestra cambios inesperados en `docs/diagnostico/`.
- Nunca subas el `.env`, archivos `.duckdb`, CSV de las fuentes, consentimientos firmados ni grabaciones. El `.gitignore` ya los excluye.

## Problemas frecuentes

| Síntoma | Causa | Qué hacer |
|---|---|---|
| `Falta PG_CLAVE en el archivo .env` | No existe el `.env` | Paso 3 de la instalación |
| `port is already allocated` | Otro programa usa el puerto 5432 o 27017 | Cambia `PG_PUERTO` o `MONGO_PUERTO` en el `.env` |
| `password authentication failed for user "lector"` | Cambiaste la clave después del primer arranque | Vuelve a la clave anterior o recrea los volúmenes (ver arriba) |
| `Cannot open encrypted database` | Cambió `DUCKDB_CLAVE` | Usa la clave original o borra el volumen `almacen` |
| `permission denied` en `salidas/` o `fuentes/csv/` (Linux) | La carpeta pertenece a otro usuario | `sudo chown -R $(id -u):$(id -g) salidas fuentes/csv` |
| `dbt debug` muestra la clave de cifrado | Así imprime dbt las opciones del perfil | Usa `verificar-dbt`, que la oculta |
