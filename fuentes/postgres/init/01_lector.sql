-- Se ejecuta una sola vez, cuando el volumen pg_datos está vacío.
-- Crea el usuario de solo lectura. Las tablas las crea el generador con fuentes/postgres/esquema.sql.
-- \getenv toma la clave del .env sin escribirla en este archivo.
\getenv clave PG_CLAVE_LECTOR
CREATE ROLE lector LOGIN PASSWORD :'clave';
GRANT CONNECT ON DATABASE inscripcion TO lector;
GRANT USAGE ON SCHEMA public TO lector;
ALTER DEFAULT PRIVILEGES FOR ROLE fundacion IN SCHEMA public GRANT SELECT ON TABLES TO lector;
