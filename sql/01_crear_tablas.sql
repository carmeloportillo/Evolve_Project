-- =====================================================================
-- 01_crear_tablas.sql · Actividad 2 (SQL) · PostgreSQL
-- Crea los esquemas `silver` (entrada, cargada desde data/silver/*.csv)
-- y `gold` (salida, la rellena el script de generación de gold).
--
-- Orden de ejecución:   01_crear_tablas.sql -> carga de silver -> generación de gold -> validación
-- Dónde vive gold: pendiente de #64. Propuesta: base PostgreSQL local (el profesor debe poder inspeccionarla).
-- Crear la base (una vez):  createdb evolve_gold        (o desde pgAdmin)
-- Ejecutar:                 psql -d evolve_gold -f sql/01_crear_tablas.sql
--                           o: python -m src.cargar_silver --crear-tablas
--
-- Repetible: borra y recrea las tablas, así que no deja duplicados si se vuelve a lanzar.
-- Restricciones: solo se declaran donde silver las garantiza (ver docs/modelo_datos.md §3).
--   Ejemplo: deuda_id se repite en 1.308 filas, así que deudas no tiene clave natural.
-- Tipos: NUMERIC donde pandas puede escribir decimales (p. ej. "3.0") por tener nulos en la columna.
-- Las columnas de cada tabla silver coinciden con las que escribe notebooks/05_limpieza_silver.ipynb.
-- Las claves `*_pk` son artificiales: no vienen en el CSV, así que la carga debe nombrar las columnas.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;

DROP TABLE IF EXISTS gold.llamadas_hora_dia, gold.conversion_fuente, gold.cliente_modelo CASCADE;
DROP TABLE IF EXISTS silver.llamadas, silver.movimientos, silver.liquidaciones, silver.deudas,
                     silver.contratos, silver.oportunidades, silver.leads, silver.funnel_cliente CASCADE;

-- ---------------------------------------------------------------------
-- SILVER (una tabla por fuente, ya limpia; las columnas booleanas son marcas de calidad)
-- ---------------------------------------------------------------------

-- Un cliente = un teléfono anonimizado que ha entrado al menos una vez como lead.
-- El orden de columnas sigue el CSV de silver (grupo_fuente/subgrupo_fuente al final).
CREATE TABLE silver.funnel_cliente (
    cliente_id                 TEXT PRIMARY KEY,
    f_primer_lead              TIMESTAMP,
    hora_local                 INTEGER,
    dia_semana                 INTEGER,
    fuente_id                  TEXT,
    familia_fuente             TEXT,
    canal                      TEXT,
    n_leads                    INTEGER,
    n_llamadas                 NUMERIC,
    n_salientes                NUMERIC,
    n_contestadas              NUMERIC,
    seg_conversacion           NUMERIC,
    min_hasta_primera_llamada  NUMERIC,
    min_hasta_primer_contacto  NUMERIC,
    n_oportunidades            NUMERIC,
    preventa_ganada            BOOLEAN,
    venta_ganada               BOOLEAN,
    ultimo_motivo_grupo        TEXT,
    deuda_total                NUMERIC,
    n_acreedores               NUMERIC,
    n_tipos_deuda              NUMERIC,
    tiene_deuda_publica        BOOLEAN,
    deuda_tarjetas             NUMERIC,
    deuda_microcreditos        NUMERIC,
    firmo                      BOOLEAN,
    producto                   TEXT,
    tarifa                     TEXT,
    dias_hasta_firma           NUMERIC,
    n_cuotas                   NUMERIC,
    cuota_mensual              NUMERIC,
    total_a_pagar              NUMERIC,
    estado_cliente             TEXT,
    baja_tras_firma            BOOLEAN,
    n_cuotas_pagadas           NUMERIC,
    n_cuotas_fallidas          NUMERIC,
    grupo_fuente               TEXT,
    subgrupo_fuente            TEXT
);

-- Un lead = una entrada de un cliente. Silver deja un solo lead por (cliente_id, fecha).
-- El orden de columnas sigue el CSV de silver.
CREATE TABLE silver.leads (
    lead_id                 TEXT PRIMARY KEY,
    cliente_id              TEXT NOT NULL REFERENCES silver.funnel_cliente (cliente_id),
    fecha                   TIMESTAMP,
    hora_local              INTEGER,
    dia_semana              INTEGER,
    fuente_id               TEXT,
    familia_fuente          TEXT,
    canal                   TEXT,
    es_nueva                BOOLEAN,
    grupo_fuente            TEXT,
    subgrupo_fuente         TEXT,
    es_nueva_inconsistente  BOOLEAN,
    UNIQUE (cliente_id, fecha)
);

-- Sin FK a funnel_cliente ni a leads: 2.182 oportunidades están fuera del funnel (legacy) y
-- 2.267 preventas no tienen lead_id. Se conservan marcadas, no se borran.
CREATE TABLE silver.oportunidades (
    opp_id                           TEXT PRIMARY KEY,
    cliente_id                       TEXT,
    lead_id                          TEXT,
    opp_origen_id                    TEXT,
    dpto                             TEXT,
    tipo_op                          TEXT,
    etapa                            TEXT,
    resultado                        TEXT,
    fecha_creacion                   TIMESTAMP,
    f_cierre                         TIMESTAMP,
    motivo_grupo                     TEXT,
    motivo                           TEXT,
    agente_id                        TEXT,
    resultado_norm                   TEXT,
    posible_duplicado_cliente_fecha  BOOLEAN,
    incoherencia_etapa_resultado     BOOLEAN,
    abierta                          BOOLEAN,
    censurada                        BOOLEAN,
    duracion_dias                    NUMERIC,
    fuera_funnel                     BOOLEAN,
    antes_primer_lead                BOOLEAN,
    preventa_sin_lead                BOOLEAN
);

CREATE TABLE silver.contratos (
    contrato_id            TEXT PRIMARY KEY,
    cliente_id             TEXT,
    opp_id                 TEXT,           -- nulo en 60 contratos (sin_oportunidad)
    producto               TEXT,
    tarifa                 TEXT,           -- nula en el 95,8 % de los contratos
    f_envio                TIMESTAMP,
    f_primera_firma        TIMESTAMP,
    f_ultima_firma         TIMESTAMP,
    n_cuotas               NUMERIC,
    cuota_mensual          NUMERIC,
    honorarios             NUMERIC,
    total_a_pagar          NUMERIC,
    f_primera_promesa      TIMESTAMP,
    estado_cliente         TEXT,
    f_baja                 TIMESTAMP,
    firmado                BOOLEAN,
    firma_antes_envio      BOOLEAN,
    dias_envio_firma       NUMERIC,
    sin_oportunidad        BOOLEAN,
    fuera_funnel           BOOLEAN,
    antes_primer_lead      BOOLEAN,
    sin_cuotas             BOOLEAN,
    cuotas_excepcion       BOOLEAN,
    cronologia_incoherente BOOLEAN
);

-- deuda_id se repite con valores distintos en 1.308 filas: no es clave. Se usa una clave artificial.
CREATE TABLE silver.deudas (
    deuda_pk          BIGSERIAL PRIMARY KEY,
    deuda_id          TEXT,
    opp_id            TEXT,
    entidad_id        TEXT,
    clase_entidad     TEXT,
    clase_deuda       TEXT,
    tipo_deuda        TEXT,
    tipo_deducido     TEXT,
    importe           NUMERIC,
    deuda_id_repetido BOOLEAN,
    importe_negativo  BOOLEAN
);

-- 890 de 1.594 liquidaciones no tienen deuda y 889 no tienen oportunidad: se conservan marcadas.
CREATE TABLE silver.liquidaciones (
    liq_pk                    BIGSERIAL PRIMARY KEY,
    liq_id                    TEXT,
    opp_id                    TEXT,
    deuda_id                  TEXT,
    etapa                     TEXT,
    f_cierre                  TIMESTAMP,
    motivo                    TEXT,
    deuda_original            NUMERIC,
    importe_acordado          NUMERIC,
    pct_descuento             NUMERIC,
    penalizacion              BOOLEAN,
    importe_real              NUMERIC,
    comision_exito            NUMERIC,
    receptor_pago             TEXT,
    sin_oportunidad           BOOLEAN,
    sin_deuda                 BOOLEAN,
    deuda_original_no_valida  BOOLEAN
);

-- Los duplicados exactos no se borran (pueden ser operaciones legítimas) y 5.608 movimientos no tienen
-- contrato (gastos y cobros de cuota): por eso no hay clave natural ni FK a contratos.
CREATE TABLE silver.movimientos (
    mov_pk             BIGSERIAL PRIMARY KEY,
    fecha              TIMESTAMP,
    sentido            TEXT,
    concepto           TEXT,
    tipo               TEXT,
    estado             TEXT,
    importe            NUMERIC,
    contrato_id        TEXT,
    cliente_id         TEXT,
    proveedor_id       TEXT,
    familia_proveedor  TEXT,
    campana_id         TEXT,
    posible_duplicado  BOOLEAN,
    sin_contrato       BOOLEAN,
    estado_desconocido BOOLEAN,
    cobro_cuota        BOOLEAN,
    importe_negativo   BOOLEAN
);

-- Sin FK a funnel_cliente: hay llamadas de clientes que nunca entraron como lead.
CREATE TABLE silver.llamadas (
    llamada_pk                 BIGSERIAL PRIMARY KEY,
    cliente_id                 TEXT NOT NULL,
    agente_id                  TEXT,
    inicio                     TIMESTAMP,
    hora_local                 INTEGER,
    dia_semana                 INTEGER,
    sentido                    TEXT,
    duracion_seg               NUMERIC,
    resultado                  TEXT,
    tipo_linea                 TEXT,
    contestada_con_duracion_0  BOOLEAN,
    duracion_extrema           BOOLEAN,
    agente_desconocido         BOOLEAN
);

CREATE INDEX ix_oportunidades_cliente ON silver.oportunidades (cliente_id);
CREATE INDEX ix_contratos_cliente     ON silver.contratos (cliente_id);
CREATE INDEX ix_deudas_opp            ON silver.deudas (opp_id);
CREATE INDEX ix_movimientos_cliente   ON silver.movimientos (cliente_id);
CREATE INDEX ix_llamadas_cliente      ON silver.llamadas (cliente_id, inicio);

-- ---------------------------------------------------------------------
-- GOLD (tres tablas, tres granularidades; las rellena el script de generación de gold)
-- Parámetros de diseño (docs/modelo_datos.md §6.1), a confirmar con el equipo:
--   ventana de contacto = 7 días desde el primer lead (las métricas de llamadas solo miran ese periodo)
--   horizonte de firma  = 30 días desde el primer lead (firmo_30d)
--   indicador objetivo  = pendiente de #67 (firmado frente a firmado y pagado; #67 añade su columna)
-- ---------------------------------------------------------------------

-- Una fila por cliente. Base del análisis estadístico y del modelo de probabilidad de firma.
-- Cada campo tiene un momento de disponibilidad (§6.1): los de "resultado" no se usan como predictores.
CREATE TABLE gold.cliente_modelo (
    -- identificación y observación
    cliente_id                   TEXT PRIMARY KEY REFERENCES silver.funnel_cliente (cliente_id),
    f_primer_lead                TIMESTAMP NOT NULL,
    dias_observados              INTEGER NOT NULL CHECK (dias_observados >= 0),
    observacion_completa         BOOLEAN NOT NULL,   -- dias_observados >= 30: firmo_30d es fiable
    -- al entrar el lead
    hora_local                   SMALLINT CHECK (hora_local BETWEEN 0 AND 23),
    dia_semana                   SMALLINT CHECK (dia_semana BETWEEN 1 AND 7),
    fuente_id                    TEXT,
    familia_fuente               TEXT,
    grupo_fuente                 TEXT,
    subgrupo_fuente              TEXT,
    canal                        TEXT,
    -- contacto en la ventana de 7 días (y siempre antes de la primera firma)
    n_leads_7d                   INTEGER NOT NULL CHECK (n_leads_7d >= 1),
    n_llamadas_7d                INTEGER NOT NULL CHECK (n_llamadas_7d >= 0),
    n_salientes_7d               INTEGER NOT NULL CHECK (n_salientes_7d BETWEEN 0 AND n_llamadas_7d),
    n_contestadas_7d             INTEGER NOT NULL CHECK (n_contestadas_7d BETWEEN 0 AND n_llamadas_7d),
    seg_conversacion_7d          NUMERIC NOT NULL CHECK (seg_conversacion_7d >= 0),
    min_hasta_primera_llamada    NUMERIC CHECK (min_hasta_primera_llamada BETWEEN 0 AND 10080),
    min_hasta_primer_contacto    NUMERIC CHECK (min_hasta_primer_contacto BETWEEN 0 AND 10080),
    -- tras llegar a oportunidad
    tiene_oportunidad            BOOLEAN NOT NULL,
    deuda_total                  NUMERIC CHECK (deuda_total >= 0),
    n_acreedores                 SMALLINT CHECK (n_acreedores BETWEEN 0 AND 8),
    deuda_tarjetas               NUMERIC CHECK (deuda_tarjetas >= 0),
    deuda_microcreditos          NUMERIC CHECK (deuda_microcreditos >= 0),
    tiene_deuda_publica          BOOLEAN,
    -- resultado (variables objetivo y descriptivas; NO son predictores)
    firmo                        BOOLEAN NOT NULL,
    firmo_30d                    BOOLEAN NOT NULL,
    dias_hasta_firma             INTEGER CHECK (dias_hasta_firma >= 0),
    producto                     TEXT CHECK (producto IN ('lso', 'programa', 'reclamacion')),
    preventa_ganada              BOOLEAN,
    venta_ganada                 BOOLEAN,
    n_oportunidades              INTEGER NOT NULL CHECK (n_oportunidades >= 0),
    CHECK (firmo OR NOT firmo_30d),                                   -- firmo_30d implica firmo
    CHECK (tiene_oportunidad = (n_oportunidades > 0)),
    CHECK (dias_hasta_firma IS NULL OR firmo)
);

-- Una fila por combinación de origen. Alimenta el cuadro de mando del embudo por fuente.
-- Las tasas se calculan solo sobre los clientes con observación completa (sin censura).
CREATE TABLE gold.conversion_fuente (
    grupo_fuente              TEXT NOT NULL,
    subgrupo_fuente           TEXT NOT NULL DEFAULT 'sin_subgrupo',
    familia_fuente            TEXT NOT NULL,
    canal                     TEXT NOT NULL,
    clientes                  INTEGER NOT NULL CHECK (clientes > 0),
    clientes_evaluables       INTEGER NOT NULL CHECK (clientes_evaluables BETWEEN 0 AND clientes),
    clientes_con_oportunidad  INTEGER NOT NULL CHECK (clientes_con_oportunidad BETWEEN 0 AND clientes_evaluables),
    clientes_firmaron_30d     INTEGER NOT NULL CHECK (clientes_firmaron_30d BETWEEN 0 AND clientes_evaluables),
    tasa_oportunidad          NUMERIC CHECK (tasa_oportunidad BETWEEN 0 AND 1),   -- nula si no hay evaluables
    tasa_firma_30d            NUMERIC CHECK (tasa_firma_30d BETWEEN 0 AND 1),
    muestra_pequena           BOOLEAN NOT NULL,                                   -- clientes_evaluables < 100
    PRIMARY KEY (grupo_fuente, subgrupo_fuente, familia_fuente, canal)
);

-- Una fila por día de la semana, hora local y sentido. Responde "cuándo se llama y cuándo se contacta".
-- Incluye todas las llamadas de silver, también las de clientes fuera del funnel.
CREATE TABLE gold.llamadas_hora_dia (
    dia_semana             SMALLINT NOT NULL CHECK (dia_semana BETWEEN 1 AND 7),
    hora_local             SMALLINT NOT NULL CHECK (hora_local BETWEEN 0 AND 23),
    sentido                TEXT NOT NULL CHECK (sentido IN ('entrante', 'saliente')),
    llamadas               INTEGER NOT NULL CHECK (llamadas > 0),
    contestadas            INTEGER NOT NULL CHECK (contestadas BETWEEN 0 AND llamadas),
    tasa_contacto          NUMERIC NOT NULL CHECK (tasa_contacto BETWEEN 0 AND 1),
    seg_conversacion       NUMERIC NOT NULL CHECK (seg_conversacion >= 0),
    muestra_pequena        BOOLEAN NOT NULL,                                      -- llamadas < 100
    PRIMARY KEY (dia_semana, hora_local, sentido)
);
