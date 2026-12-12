# Datos del proyecto (Idea 1 — funnel de ventas)

Datos reales de una empresa de gestión de deudas, **anonimizados antes de salir de la empresa**.
Están en una base de datos PostgreSQL (Supabase), esquema `evolve_anon`, con un usuario de
**solo lectura**.

## Cómo acceder

1. Pide a Carmelo tu usuario personal y su cadena de conexión (se comparte **solo por privado**).
2. Copia `.env.example` a `.env` y pega la cadena en `EVOLVE_DB_URL`.
3. Instala dependencias: `python -m pip install -r requirements.txt`.
4. En Python o en un notebook:

```python
from src.datos import cargar, consulta

funnel = cargar("funnel_cliente")                       # tabla completa
llamadas = cargar("llamadas", limite=1000)              # primeras 1000 filas
conv = consulta("""
    select familia_fuente, count(*) as clientes, avg(firmo::int) as conversion
    from evolve_anon.funnel_cliente
    group by 1 order by 2 desc
""")
```

> ⚠️ No subas al repo la cadena de conexión, el `.env` ni extracciones de datos
> (`data/raw/` y `data/processed/` están en `.gitignore`).

## Qué se ha hecho para anonimizar

| Elemento | Tratamiento |
|---|---|
| Clientes | Teléfono sustituido por un ID (`C000123`) no reversible desde este proyecto. |
| Agentes | Nombre e IDs de sistemas eliminados → `A01`, `A02`… |
| Oportunidades, contratos, leads, deudas | IDs nuevos (`O…`, `K…`, `L…`, `D…`, `Q…`). |
| Fuentes, afiliados, campañas, entidades | Códigos genéricos (`F01`, `CAMP01`, `E001`) + una **familia** legible. Entidades con < 5 casos → `E_OTRAS`. |
| Importes | Multiplicados por un **factor constante desconocido**: los ratios, porcentajes y comparaciones son válidos; los euros absolutos **no** son reales. |
| Fechas | Desplazadas un número **desconocido de semanas**: duraciones, día de la semana y estacionalidad semanal se conservan; las fechas de calendario **no** son reales. |
| `hora_local`, `dia_semana` | Calculados con la fecha **original** (hora de Madrid): sí son reales. |
| Textos | Motivos sin nombre de la empresa ni de competidores. |
| Excluido | Nombres, comentarios libres, historial de cambios, ausencias del personal. |

Periodo cubierto: unas **11 semanas** (otoño). Es poco para estacionalidad o para estudiar bajas a largo plazo.

## Relaciones entre tablas

```
leads ──cliente_id──► funnel_cliente ◄──cliente_id── llamadas
  │                         ▲
lead_id                 cliente_id
  ▼                         │
oportunidades ──opp_id──► deudas ◄──deuda_id── liquidaciones
  │   ▲ opp_origen_id (venta → su preventa)
  │
  └──opp_id──► contratos ──contrato_id──► movimientos
               asignaciones (opp_id, agente_id) · agentes (agente_id)
```

## Tablas

### `funnel_cliente` — una fila por cliente (tabla principal de análisis)

Cliente = teléfono que ha entrado al menos una vez como lead. Las métricas de llamadas
cuentan solo lo ocurrido **después** de su primer lead.

| Columna | Descripción |
|---|---|
| `cliente_id` | ID anónimo del cliente. |
| `f_primer_lead` | Fecha/hora del primer lead (desplazada). |
| `hora_local`, `dia_semana` | Hora (0–23) y día ISO (1 = lunes) del primer lead, reales. |
| `fuente_id`, `familia_fuente`, `canal` | Origen del primer lead: código, familia (`base_grupo`, `afiliado`, `meta`, `google`, `whatsapp`, `campana_propia`, `web_propia`, `otra`) y canal (`landing`, `comentario`, `whatsapp`). |
| `grupo_fuente`, `subgrupo_fuente` | Relación con la fuente: `base_grupo` (base de leads adquirida a una empresa vinculada; subgrupo `bruta` o `reactivada` tras una campaña de reactivación), `pagada_gestionada` (Meta, Google, WhatsApp), `comercial` (afiliados), `propia` (web). Añadidas el 12/12/2026. |
| `n_leads` | Veces que ha entrado como lead (repeticiones). |
| `n_llamadas`, `n_salientes`, `n_contestadas` | Llamadas totales, salientes y contestadas (`answered` o `done`). |
| `seg_conversacion` | Segundos totales en llamadas contestadas. |
| `min_hasta_primera_llamada` | Minutos desde el primer lead hasta la primera llamada saliente (*speed to lead*). |
| `min_hasta_primer_contacto` | Minutos hasta la primera llamada contestada. |
| `n_oportunidades` | Oportunidades abiertas en el CRM. |
| `preventa_ganada`, `venta_ganada` | Si superó la fase de preventa / de venta. |
| `ultimo_motivo_grupo` | Motivo de cierre más reciente, agrupado (`Perdido`, `No perfila`, `Devuelta`…). |
| `deuda_total`, `n_acreedores`, `n_tipos_deuda` | Deuda declarada en la oportunidad más completa. **Tope**: `deuda_total` ≤ 100.000 y `n_acreedores` ≤ 8 (8 = "8 o más"). **Nulo** si el cliente no tiene ninguna deuda registrada (corregido el 12/12/2026: antes aparecía el valor de tope). |
| `tiene_deuda_publica`, `deuda_tarjetas`, `deuda_microcreditos` | Detalle del tipo de deuda (mismo tope de 100.000). `0` si el cliente tiene deudas pero no de ese tipo; nulo si no tiene ninguna. |
| **`firmo`** | **Variable objetivo**: ha firmado al menos un contrato. |
| `producto`, `tarifa` | Producto (`lso`, `programa`, `reclamacion`) y modalidad (`cuotas_12`, `unico`…) del primer contrato. |
| `dias_hasta_firma` | Días desde el primer lead hasta la primera firma. |
| `n_cuotas`, `cuota_mensual`, `total_a_pagar` | Condiciones del contrato (importes transformados). |
| `estado_cliente`, `baja_tras_firma` | Estado actual y si se ha dado de baja (o está en propuesta de baja). |
| `n_cuotas_pagadas`, `n_cuotas_fallidas` | Cobros de cuotas pagados y fallidos. |

> Solo ~4.700 clientes tienen la deuda detallada (la deuda se registra cuando el cliente
> llega a oportunidad). Para el modelo de firma conviene trabajar con ese subconjunto o
> tratar los nulos de forma explícita.

### `leads` — cada entrada de un teléfono como lead
`lead_id`, `cliente_id`, `fecha`, `hora_local`, `dia_semana`, `fuente_id`, `familia_fuente`, `grupo_fuente`, `subgrupo_fuente`, `canal`, `es_nueva` (marca de lead nuevo que trae el sistema de origen).

### `llamadas` — cada llamada de la centralita (~414.000)
`cliente_id`, `agente_id`, `inicio`, `hora_local`, `dia_semana`, `sentido` (`entrante`/`saliente`), `duracion_seg`, `resultado` (`answered`, `done`, `no_answer`, `busy`, `voicemail`, `short_answer`, `dropped`), `tipo_linea` (`pool_saliente`, `dialer`, `meta`, `google_ads`, `fijo`…).

### `oportunidades` — oportunidades del CRM
`opp_id`, `cliente_id`, `lead_id`, `opp_origen_id` (en las de venta, la preventa de la que vienen), `dpto` (`preventa`/`venta`), `tipo_op` (`lso`, `programa`, `reclamacion`), `etapa`, `resultado`, `fecha_creacion`, `f_cierre`, `motivo_grupo`, `motivo`, `agente_id`.

### `deudas` — deudas declaradas por oportunidad
`deuda_id`, `opp_id`, `entidad_id`, `clase_entidad` (`banco`, `financiera`, `fondo`, `microfinanciera`…), `clase_deuda` (`privada`, `publica`, `especial`), `tipo_deuda` (`prestamo`, `tarjeta`, `microcredito`, `descubierto`), `tipo_deducido`, `importe`.

### `contratos`
`contrato_id`, `cliente_id`, `opp_id`, `producto`, `tarifa`, `f_envio`, `f_primera_firma`, `f_ultima_firma`, `n_cuotas`, `cuota_mensual`, `honorarios`, `total_a_pagar`, `f_primera_promesa`, `estado_cliente` (`activo`, `baja`, `graduado`…), `f_baja`.

### `liquidaciones` — acuerdos negociados con acreedores
`liq_id`, `opp_id`, `deuda_id`, `etapa`, `f_cierre`, `motivo`, `deuda_original`, `importe_acordado`, `pct_descuento`, `penalizacion`, `importe_real`, `comision_exito`, `receptor_pago` (`cliente`/`empresa`).

### `movimientos` — cobros e importes de gasto
`fecha`, `sentido` (`ingreso`/`gasto`), `concepto` (`cuota`, `cpa`, `publicidad`, `recupero`), `tipo`, `estado` (`pagado`, `fallido`, `pendiente`, `anulado`), `importe`, `contrato_id`, `cliente_id`, `proveedor_id`, `familia_proveedor`, `campana_id`. Útil para coste por canal (CAC).

### `asignaciones`, `agentes`, `agentes_roles`
Qué agente lleva cada oportunidad y cuándo; rol (`preventa`, `venta`, `gestor`, `otro`), país (`es`, `co`) y fechas de alta/baja de cada agente.

## Precauciones al analizar

- Los importes y fechas absolutas no son reales: usa ratios, porcentajes y duraciones.
- Correlación ≠ causalidad (p. ej. *speed to lead*): las recomendaciones deberían validarse con pruebas.
- No intentes reidentificar personas ni la empresa, ni cruces estos datos con otras fuentes.
