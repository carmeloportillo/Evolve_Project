-- =====================================================================
-- 02_generar_gold.sql ? Actividad 2 (SQL) ? PostgreSQL
-- Genera las tablas gold a partir de silver.
--
-- Requisitos: haber ejecutado sql/01_crear_tablas.sql y cargado silver
--             (python -m src.cargar_silver --crear-tablas).
-- Ejecutar:   psql -d evolve_gold -f sql/02_generar_gold.sql
--
-- Repetible: vacía y repuebla gold en una transacción (sin duplicados).
-- Reglas de negocio (docs/modelo_datos.md):
--   - fin_extraccion = max(silver.leads.fecha)
--   - ventana de contacto = 7 d?as desde f_primer_lead
--   - las llamadas de la ventana se cortan antes de la primera firma
--   - horizonte de firma = 30 d?as (firmo_30d); fiable solo si observacion_completa
--   - contestada = resultado IN ('answered','done')
--   - los campos de resultado no son predictores (se calculan para evaluaci?n/an?lisis)
-- =====================================================================

BEGIN;

TRUNCATE TABLE gold.cliente_modelo, gold.conversion_fuente, gold.llamadas_hora_dia;

-- ---------------------------------------------------------------------
-- 1) gold.cliente_modelo (una fila por cliente)
-- ---------------------------------------------------------------------
WITH parametros AS (
    SELECT MAX(fecha) AS fin_extraccion
    FROM silver.leads
),
contratos_cliente AS (
    SELECT
        cliente_id,
        BOOL_OR(firmado) AS firmo_contrato,
        MIN(f_primera_firma) FILTER (WHERE firmado) AS f_primera_firma
    FROM silver.contratos
    GROUP BY cliente_id
),
producto_primer_firma AS (
    -- Una fila por cliente firmado: producto del contrato con menor f_primera_firma.
    SELECT DISTINCT ON (cliente_id)
        cliente_id,
        producto AS producto_primer_firma
    FROM silver.contratos
    WHERE firmado
    ORDER BY cliente_id, f_primera_firma ASC NULLS LAST, contrato_id ASC
),
oportunidades_cliente AS (
    SELECT
        cliente_id,
        COUNT(*) AS n_oportunidades
    FROM silver.oportunidades
    GROUP BY cliente_id
),
leads_7d AS (
    SELECT
        l.cliente_id,
        COUNT(*) AS n_leads_7d
    FROM silver.leads l
    JOIN silver.funnel_cliente f ON f.cliente_id = l.cliente_id
    WHERE l.fecha >= f.f_primer_lead
      AND l.fecha < f.f_primer_lead + INTERVAL '7 days'
    GROUP BY l.cliente_id
),
llamadas_base AS (
    -- Llamadas dentro de la ventana de 7 d?as y antes de la primera firma.
    SELECT
        f.cliente_id,
        f.f_primer_lead,
        ll.inicio,
        ll.sentido,
        ll.resultado,
        ll.duracion_seg,
        CASE
            WHEN cc.f_primera_firma IS NULL THEN f.f_primer_lead + INTERVAL '7 days'
            ELSE LEAST(f.f_primer_lead + INTERVAL '7 days', cc.f_primera_firma)
        END AS limite_ventana
    FROM silver.funnel_cliente f
    LEFT JOIN contratos_cliente cc ON cc.cliente_id = f.cliente_id
    JOIN silver.llamadas ll ON ll.cliente_id = f.cliente_id
    WHERE ll.inicio >= f.f_primer_lead
),
llamadas_7d AS (
    SELECT
        cliente_id,
        COUNT(*) AS n_llamadas_7d,
        COUNT(*) FILTER (WHERE sentido = 'saliente') AS n_salientes_7d,
        COUNT(*) FILTER (WHERE resultado IN ('answered', 'done')) AS n_contestadas_7d,
        COALESCE(
            SUM(duracion_seg) FILTER (WHERE resultado IN ('answered', 'done')),
            0
        ) AS seg_conversacion_7d,
        MIN(inicio) FILTER (WHERE sentido = 'saliente') AS inicio_primera_saliente,
        MIN(inicio) FILTER (WHERE resultado IN ('answered', 'done')) AS inicio_primer_contacto
    FROM llamadas_base
    WHERE inicio < limite_ventana
    GROUP BY cliente_id
),
base AS (
    SELECT
        f.cliente_id,
        f.f_primer_lead,
        (p.fin_extraccion::date - f.f_primer_lead::date) AS dias_observados,
        ((p.fin_extraccion::date - f.f_primer_lead::date) >= 30) AS observacion_completa,
        f.hora_local,
        f.dia_semana,
        f.fuente_id,
        f.familia_fuente,
        f.grupo_fuente,
        f.subgrupo_fuente,
        f.canal,
        COALESCE(l7.n_leads_7d, 0) AS n_leads_7d,
        COALESCE(ll7.n_llamadas_7d, 0) AS n_llamadas_7d,
        COALESCE(ll7.n_salientes_7d, 0) AS n_salientes_7d,
        COALESCE(ll7.n_contestadas_7d, 0) AS n_contestadas_7d,
        COALESCE(ll7.seg_conversacion_7d, 0) AS seg_conversacion_7d,
        CASE
            WHEN ll7.inicio_primera_saliente IS NULL THEN NULL
            ELSE ROUND(EXTRACT(EPOCH FROM (ll7.inicio_primera_saliente - f.f_primer_lead)) / 60.0, 2)
        END AS min_hasta_primera_llamada,
        CASE
            WHEN ll7.inicio_primer_contacto IS NULL THEN NULL
            ELSE ROUND(EXTRACT(EPOCH FROM (ll7.inicio_primer_contacto - f.f_primer_lead)) / 60.0, 2)
        END AS min_hasta_primer_contacto,
        COALESCE(oc.n_oportunidades, 0) AS n_oportunidades,
        (COALESCE(oc.n_oportunidades, 0) > 0) AS tiene_oportunidad,
        f.deuda_total,
        f.n_acreedores,
        f.deuda_tarjetas,
        f.deuda_microcreditos,
        f.tiene_deuda_publica,
        COALESCE(cc.firmo_contrato, FALSE) AS firmo,
        cc.f_primera_firma,
        pf.producto_primer_firma AS producto,
        f.preventa_ganada,
        f.venta_ganada
    FROM silver.funnel_cliente f
    CROSS JOIN parametros p
    LEFT JOIN contratos_cliente cc ON cc.cliente_id = f.cliente_id
    LEFT JOIN producto_primer_firma pf ON pf.cliente_id = f.cliente_id
    LEFT JOIN oportunidades_cliente oc ON oc.cliente_id = f.cliente_id
    LEFT JOIN leads_7d l7 ON l7.cliente_id = f.cliente_id
    LEFT JOIN llamadas_7d ll7 ON ll7.cliente_id = f.cliente_id
)
INSERT INTO gold.cliente_modelo (
    cliente_id,
    f_primer_lead,
    dias_observados,
    observacion_completa,
    hora_local,
    dia_semana,
    fuente_id,
    familia_fuente,
    grupo_fuente,
    subgrupo_fuente,
    canal,
    n_leads_7d,
    n_llamadas_7d,
    n_salientes_7d,
    n_contestadas_7d,
    seg_conversacion_7d,
    min_hasta_primera_llamada,
    min_hasta_primer_contacto,
    tiene_oportunidad,
    deuda_total,
    n_acreedores,
    deuda_tarjetas,
    deuda_microcreditos,
    tiene_deuda_publica,
    firmo,
    firmo_30d,
    dias_hasta_firma,
    producto,
    preventa_ganada,
    venta_ganada,
    n_oportunidades
)
SELECT
    cliente_id,
    f_primer_lead,
    dias_observados,
    observacion_completa,
    hora_local::SMALLINT,
    dia_semana::SMALLINT,
    fuente_id,
    familia_fuente,
    grupo_fuente,
    subgrupo_fuente,
    canal,
    n_leads_7d,
    n_llamadas_7d,
    n_salientes_7d,
    n_contestadas_7d,
    seg_conversacion_7d,
    min_hasta_primera_llamada,
    min_hasta_primer_contacto,
    tiene_oportunidad,
    deuda_total,
    n_acreedores::SMALLINT,
    deuda_tarjetas,
    deuda_microcreditos,
    tiene_deuda_publica,
    firmo,
    CASE
        WHEN f_primera_firma IS NULL THEN FALSE
        WHEN f_primera_firma < f_primer_lead THEN FALSE
        WHEN (f_primera_firma::date - f_primer_lead::date) <= 30 THEN TRUE
        ELSE FALSE
    END AS firmo_30d,
    CASE
        WHEN f_primera_firma IS NULL THEN NULL
        WHEN f_primera_firma < f_primer_lead THEN NULL
        ELSE (f_primera_firma::date - f_primer_lead::date)
    END AS dias_hasta_firma,
    producto,
    preventa_ganada,
    venta_ganada,
    n_oportunidades
FROM base;

-- ---------------------------------------------------------------------
-- 2) gold.conversion_fuente (una fila por combinaci?n de origen)
--    Tasas calculadas solo sobre clientes con observaci?n completa.
-- ---------------------------------------------------------------------
INSERT INTO gold.conversion_fuente (
    grupo_fuente,
    subgrupo_fuente,
    familia_fuente,
    canal,
    clientes,
    clientes_evaluables,
    clientes_con_oportunidad,
    clientes_firmaron_30d,
    tasa_oportunidad,
    tasa_firma_30d,
    muestra_pequena
)
SELECT
    COALESCE(grupo_fuente, 'desconocido') AS grupo_fuente,
    COALESCE(subgrupo_fuente, 'sin_subgrupo') AS subgrupo_fuente,
    COALESCE(familia_fuente, 'desconocido') AS familia_fuente,
    COALESCE(canal, 'desconocido') AS canal,
    COUNT(*) AS clientes,
    COUNT(*) FILTER (WHERE observacion_completa) AS clientes_evaluables,
    COUNT(*) FILTER (WHERE observacion_completa AND tiene_oportunidad) AS clientes_con_oportunidad,
    COUNT(*) FILTER (WHERE observacion_completa AND firmo_30d) AS clientes_firmaron_30d,
    CASE
        WHEN COUNT(*) FILTER (WHERE observacion_completa) = 0 THEN NULL
        ELSE ROUND(
            COUNT(*) FILTER (WHERE observacion_completa AND tiene_oportunidad)::NUMERIC
            / COUNT(*) FILTER (WHERE observacion_completa),
            6
        )
    END AS tasa_oportunidad,
    CASE
        WHEN COUNT(*) FILTER (WHERE observacion_completa) = 0 THEN NULL
        ELSE ROUND(
            COUNT(*) FILTER (WHERE observacion_completa AND firmo_30d)::NUMERIC
            / COUNT(*) FILTER (WHERE observacion_completa),
            6
        )
    END AS tasa_firma_30d,
    (COUNT(*) FILTER (WHERE observacion_completa) < 100) AS muestra_pequena
FROM gold.cliente_modelo
GROUP BY
    COALESCE(grupo_fuente, 'desconocido'),
    COALESCE(subgrupo_fuente, 'sin_subgrupo'),
    COALESCE(familia_fuente, 'desconocido'),
    COALESCE(canal, 'desconocido');

-- ---------------------------------------------------------------------
-- 3) gold.llamadas_hora_dia (d?a, hora local, sentido)
--    Incluye todas las llamadas de silver (tambi?n fuera del funnel).
-- ---------------------------------------------------------------------
INSERT INTO gold.llamadas_hora_dia (
    dia_semana,
    hora_local,
    sentido,
    llamadas,
    contestadas,
    tasa_contacto,
    seg_conversacion,
    muestra_pequena
)
SELECT
    dia_semana::SMALLINT,
    hora_local::SMALLINT,
    sentido,
    COUNT(*) AS llamadas,
    COUNT(*) FILTER (WHERE resultado IN ('answered', 'done')) AS contestadas,
    ROUND(
        COUNT(*) FILTER (WHERE resultado IN ('answered', 'done'))::NUMERIC / COUNT(*),
        6
    ) AS tasa_contacto,
    COALESCE(SUM(duracion_seg) FILTER (WHERE resultado IN ('answered', 'done')), 0) AS seg_conversacion,
    (COUNT(*) < 100) AS muestra_pequena
FROM silver.llamadas
WHERE dia_semana IS NOT NULL
  AND hora_local IS NOT NULL
  AND sentido IS NOT NULL
GROUP BY dia_semana, hora_local, sentido;

COMMIT;

-- ---------------------------------------------------------------------
-- Comprobaciones r?pidas (ejecutar manualmente si se desea)
-- ---------------------------------------------------------------------
-- SELECT COUNT(*) AS filas_cliente_modelo FROM gold.cliente_modelo; -- esperado: 54448
-- SELECT COUNT(*) AS clientes_funnel FROM silver.funnel_cliente;     -- debe coincidir
-- SELECT COUNT(*) FROM gold.cliente_modelo WHERE n_leads_7d < 1;      -- esperado: 0
-- SELECT COUNT(*) FROM gold.cliente_modelo WHERE firmo_30d AND NOT firmo; -- esperado: 0
-- SELECT SUM(clientes) FROM gold.conversion_fuente;                  -- esperado: 54448
-- SELECT sentido, SUM(llamadas), SUM(contestadas) FROM gold.llamadas_hora_dia GROUP BY sentido;
