-- Sistema de inscripción de la Fundación La Luna (simulado).
-- Es una base heredada: casi todas las columnas aceptan vacíos y el documento se guarda como texto,
-- por eso puede llegar con puntos o espacios. El generador ejecuta este archivo antes de cada carga.

DROP TABLE IF EXISTS inscripciones, beneficiarios, hogares, promotores, programas CASCADE;

CREATE TABLE programas (
    programa_id  smallint PRIMARY KEY,
    codigo       varchar(6)  NOT NULL UNIQUE,
    nombre       varchar(80) NOT NULL,
    linea        varchar(30) NOT NULL,
    edad_minima  smallint,
    edad_maxima  smallint
);

CREATE TABLE promotores (
    promotor_id    smallint PRIMARY KEY,
    codigo         varchar(6) NOT NULL UNIQUE,
    nombres        varchar(60),
    apellidos      varchar(60),
    sede           varchar(10),
    fecha_ingreso  date
);

CREATE TABLE hogares (
    hogar_id          integer PRIMARY KEY,
    direccion         varchar(80),
    barrio            varchar(60),
    municipio_codigo  char(5),
    zona              varchar(10),
    estrato           smallint,
    tipo_vivienda     varchar(20),
    sede              varchar(10),
    promotor_id       smallint REFERENCES promotores,
    fecha_registro    date
);

CREATE TABLE beneficiarios (
    beneficiario_id           integer PRIMARY KEY,
    hogar_id                  integer REFERENCES hogares,
    tipo_documento            varchar(3),
    documento                 varchar(20),
    nombres                   varchar(60),
    apellidos                 varchar(60),
    fecha_nacimiento          date,
    sexo                      char(1),
    telefono                  varchar(20),
    es_menor_de_edad          boolean,
    representante_id          integer,
    autoriza_tratamiento      boolean,
    autoriza_datos_sensibles  boolean,
    fecha_autorizacion        date,
    medio_autorizacion        varchar(20),
    fecha_registro            date
);

CREATE TABLE inscripciones (
    inscripcion_id     integer PRIMARY KEY,
    beneficiario_id    integer REFERENCES beneficiarios,
    programa_id        smallint REFERENCES programas,
    fecha_inscripcion  date,
    estado             varchar(12),
    fecha_retiro       date
);
