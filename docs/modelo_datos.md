# Modelo de datos (Actividad 2 · SQL)

Diseño de la base de datos del proyecto: entrada **silver**, salida **gold** y cómo se relacionan.
Los scripts están en [`sql/`](../sql/). Este documento recoge el diseño del modelo (#63). El diccionario y el
contrato de datos de gold los completa #65 a partir de la §6; la carga y la generación de gold (#64) parten de
`sql/01_crear_tablas.sql`. Estado: **diseño propuesto, pendiente de validar con el equipo**.

## 1. Motor y esquemas

- **Motor:** PostgreSQL. Las tablas de Supabase (`evolve_anon`) son de solo lectura, así que gold necesita un sitio
  con escritura.
- **Dónde vive gold: pendiente de #64.** Propuesta: una base PostgreSQL local (`evolve_gold`) creada con los scripts
  de `sql/`. Condición: el profesor tiene que poder inspeccionar gold, así que la decisión final (esquema con
  escritura en Supabase o base local con una vía de revisión) se acuerda con él.
- **Esquema `silver`:** una tabla por fuente, ya limpia, cargada desde `data/silver/*.csv`.
- **Esquema `gold`:** tablas materializadas para el análisis, creadas con SQL a partir de `silver`.
- **Reconstrucción prevista:** `01_crear_tablas.sql` (este modelo) → carga de silver → generación de gold →
  validación. Los dos últimos pasos son otras partes de la entrega. `01_crear_tablas.sql` borra y recrea las
  tablas, así que repetirlo no duplica filas.

## 2. Qué debe permitir la capa gold

| Uso | Quién lo consume | Pregunta que responde | Tabla |
|---|---|---|---|
| Modelar la probabilidad de firma | Estadística y ML | Con lo que se sabe en la primera semana, ¿qué clientes firmarán en 30 días? | `gold.cliente_modelo` |
| Comparar el embudo por origen | Cuadro de mando | ¿Qué fuentes traen más oportunidades y firmas, y con cuánta muestra? | `gold.conversion_fuente` |
| Ver cuándo se llama y se contacta | Cuadro de mando, dirección comercial | ¿En qué día y hora se contesta más? | `gold.llamadas_hora_dia` |

## 3. Entrada: tablas silver

| Tabla | Una fila es… | Filas | Clave | Notas de integridad |
|---|---|---|---|---|
| `funnel_cliente` | un cliente (teléfono anonimizado con al menos un lead) | 54.448 | `cliente_id` | Sus métricas de llamadas incluyen las posteriores a la firma. |
| `leads` | una entrada como lead | 102.468 | `lead_id`; único `(cliente_id, fecha)` | FK a `funnel_cliente`. |
| `oportunidades` | una oportunidad del CRM | 25.912 | `opp_id` | Sin FK: 2.182 fuera del funnel (legacy) y 2.267 preventas sin `lead_id`. |
| `contratos` | un contrato | 3.019 | `contrato_id` | Sin FK: 60 sin oportunidad y 405 fuera del funnel. |
| `deudas` | una deuda declarada | 28.603 | `deuda_pk` (artificial) | `deuda_id` se repite en 1.308 filas con valores distintos: no es clave. |
| `liquidaciones` | un acuerdo con un acreedor | 1.594 | `liq_pk` (artificial) | 890 sin deuda y 889 sin oportunidad: no se pueden enlazar. |
| `movimientos` | un cobro o un gasto | 6.464 | `mov_pk` (artificial) | 5.608 sin `contrato_id`; los duplicados exactos se conservan marcados. |
| `llamadas` | una llamada de la centralita | 412.106 | `llamada_pk` (artificial) | Incluye clientes que nunca fueron lead. |

Las restricciones solo se declaran donde silver las garantiza. Declarar una FK que los datos incumplen haría
fallar la carga o obligaría a borrar filas en silencio, y el criterio del proyecto es **no eliminar en silencio**.

## 4. Diagrama

```mermaid
erDiagram
    FUNNEL_CLIENTE ||--o{ LEADS : "cliente_id"
    FUNNEL_CLIENTE ||--o{ LLAMADAS : "cliente_id (parcial)"
    LEADS |o--o{ OPORTUNIDADES : "lead_id (parcial)"
    OPORTUNIDADES |o--o{ DEUDAS : "opp_id (sin comprobar)"
    OPORTUNIDADES |o--o{ CONTRATOS : "opp_id (parcial)"
    CONTRATOS |o--o{ MOVIMIENTOS : "contrato_id (parcial)"
    DEUDAS |o--o{ LIQUIDACIONES : "deuda_id (parcial)"
    FUNNEL_CLIENTE ||--|| CLIENTE_MODELO : "cliente_id"
    CONVERSION_FUENTE ||..o{ CLIENTE_MODELO : "agrupa por origen"
    LLAMADAS_HORA_DIA ||..o{ LLAMADAS : "agrupa por dia, hora y sentido"

    FUNNEL_CLIENTE {
        text cliente_id PK
        timestamp f_primer_lead
        boolean firmo
    }
    LEADS {
        text lead_id PK
        text cliente_id FK "UNIQUE con fecha"
        timestamp fecha
    }
    OPORTUNIDADES {
        text opp_id PK
        text cliente_id "sin FK"
        text lead_id "sin FK"
    }
    CONTRATOS {
        text contrato_id PK
        text cliente_id "sin FK"
        text opp_id "sin FK"
    }
    DEUDAS {
        bigint deuda_pk PK
        text deuda_id "no unico"
        text opp_id "sin FK"
    }
    LIQUIDACIONES {
        bigint liq_pk PK
        text deuda_id "sin FK"
        text opp_id "sin FK"
    }
    MOVIMIENTOS {
        bigint mov_pk PK
        text contrato_id "sin FK"
        text cliente_id "sin FK"
    }
    LLAMADAS {
        bigint llamada_pk PK
        text cliente_id "sin FK"
        timestamp inicio
    }
    CLIENTE_MODELO {
        text cliente_id PK, FK
        boolean observacion_completa
        boolean firmo_30d "propuesto, #67"
    }
    CONVERSION_FUENTE {
        text grupo_fuente PK
        text subgrupo_fuente PK
        text familia_fuente PK
        text canal PK
        boolean muestra_pequena
    }
    LLAMADAS_HORA_DIA {
        smallint dia_semana PK
        smallint hora_local PK
        text sentido PK
    }
```

Línea continua: relación entre tablas silver o entre silver y `cliente_modelo`. Línea de puntos: tabla gold que
resume otra por agrupación (no hay clave foránea). «Parcial» significa que la relación existe pero no todas las
filas tienen correspondencia (ver §3), por eso no se declara clave foránea; «sin comprobar», que aún no se ha
medido si hay huérfanos (§11). Las tres tablas gold salen de silver;
`conversion_fuente` se calcula sobre `cliente_modelo`.

## 5. Relaciones y control de filas

| Unión | Cardinalidad esperada | Cómo se evita multiplicar o perder filas |
|---|---|---|
| `funnel_cliente` → `leads` | 1 a N | `leads` se agrega por cliente (solo los de la ventana de 7 días) antes de unir. |
| `funnel_cliente` → `llamadas` | 1 a N (algunos clientes sin llamadas) | Se agrega por cliente en una subconsulta y se une con `LEFT JOIN`; los clientes sin llamadas quedan en 0. Las llamadas de clientes que nunca fueron lead **no entran** en `cliente_modelo`, pero sí en `llamadas_hora_dia`: los totales de ambas tablas no tienen por qué coincidir. |
| `funnel_cliente` → `oportunidades` | 1 a N | Se cuenta por cliente antes de unir; `n_oportunidades = 0` si no hay. |
| `funnel_cliente` → `contratos` | 1 a N | Un cliente puede tener varios contratos: se reduce a una fila por cliente (`bool_or(firmado)`, `min(f_primera_firma)`) antes de unir. |
| `deudas` → `liquidaciones` | N a N por `deuda_id` repetido | **No se usa en gold.** Hasta decidir qué fila vale, la deuda sale de `funnel_cliente`. |
| `movimientos` → `contratos` | N a 1, con 5.608 sin contrato | **No se usa en gold** por ahora: los cobros de cuota deberán enlazarse por `cliente_id`. |

Al generar gold hay que contar las filas antes y después de cada unión: `cliente_modelo` debe tener exactamente las 54.448 filas de `funnel_cliente`.

## 6. Salida: tablas gold

### 6.1 `gold.cliente_modelo`

- **Granularidad:** una fila por cliente. Es el nivel de la variable objetivo y de `funnel_cliente`; agregar más
  perdería las variables de origen y contacto.
- **Clave:** `cliente_id` (PK y FK a `silver.funnel_cliente`). Filas esperadas: 54.448.
- **Punto de predicción.** El modelo se sitúa **7 días después del primer lead**: solo puede usar lo que se sabe en
  ese momento. Por eso las métricas de contacto se calculan en una **ventana fija de 7 días** (y siempre antes de la
  primera firma), igual para todos los clientes. Contar «todas las llamadas hasta la firma» sería fuga: quien firma
  pronto acumula pocas llamadas y quien no firma, todas las de la extracción.
- **Censura.** Con 11 semanas de datos, un cliente que entró hace pocos días aún no ha podido firmar. Por eso se
  propone un horizonte de 30 días (`firmo_30d`), fiable solo cuando `observacion_completa` es verdadero (al menos
  30 días observados). Los clientes sin observación completa se quedan en la tabla, pero no se usan para entrenar
  ni para calcular tasas.
- **Indicador objetivo: pendiente de #67** (firmado frente a firmado y pagado). Gold llevará las dos columnas, `firmo`
  y la de firmado y pagado, que añade #67. `firmo_30d` es una propuesta de horizonte que se aplicará al indicador que
  se elija.
- Los **7 y 30 días son una propuesta**: se fijarán con el equipo a partir de la distribución de `dias_hasta_firma`.

**Momento de disponibilidad.** Cada campo lleva cuándo se conoce. Los de *resultado* son consecuencia de firmar
(o de no hacerlo) y **nunca** deben entrar como predictores.

| Campo | Significado | Tipo | Nulos | Disponible | Origen / fórmula |
|---|---|---|---|---|---|
| `cliente_id` | Identificador anónimo del cliente | texto | no | — | `silver.funnel_cliente.cliente_id` |
| `f_primer_lead` | Fecha del primer lead (desplazada, no real) | timestamp | no | — | `silver.funnel_cliente` |
| `dias_observados` | Días entre el primer lead y el final de la extracción | entero | no | — | `fin_extraccion − f_primer_lead`, con `fin_extraccion = max(silver.leads.fecha)` |
| `observacion_completa` | Hay al menos 30 días observados: `firmo_30d` es fiable | bool | no | — | `dias_observados >= 30` |
| `hora_local`, `dia_semana` | Hora (0–23) y día ISO (1 = lunes) del primer lead; reales | entero | no | al entrar | `silver.funnel_cliente` |
| `fuente_id`, `familia_fuente`, `grupo_fuente`, `subgrupo_fuente`, `canal` | Origen del primer lead | texto | sí | al entrar | `silver.funnel_cliente` |
| `n_leads_7d` | Entradas como lead en la ventana (≥ 1) | entero | no | 7 días | `count(*)` de `silver.leads` con `fecha < f_primer_lead + 7 días` |
| `n_llamadas_7d`, `n_salientes_7d`, `n_contestadas_7d` | Llamadas, salientes y contestadas (`answered` o `done`) en la ventana | entero | no (0 si no hay) | 7 días | `count(*)` de `silver.llamadas` con `inicio` entre `f_primer_lead` y el primero de `f_primer_lead + 7 días` o `f_primera_firma` |
| `seg_conversacion_7d` | Segundos en llamadas contestadas en la ventana | numérico | no (0) | 7 días | `sum(duracion_seg)` de esas contestadas |
| `min_hasta_primera_llamada` | Minutos del primer lead a la primera llamada saliente | numérico | sí: nulo si no la hubo en la ventana | 7 días | `min(inicio) − f_primer_lead` (≤ 10.080 min) |
| `min_hasta_primer_contacto` | Minutos hasta la primera llamada contestada | numérico | sí, ídem | 7 días | ídem con contestadas |
| `tiene_oportunidad` | Llegó a oportunidad | bool | no | tras oportunidad | existe alguna fila en `silver.oportunidades` |
| `deuda_total`, `n_acreedores`, `deuda_tarjetas`, `deuda_microcreditos`, `tiene_deuda_publica` | Deuda declarada (importes transformados; tope 100.000 y 8 acreedores) | numérico / bool | **sí**: solo ~4.700 clientes | tras oportunidad | `silver.funnel_cliente` |
| `firmo_30d` | Indicador propuesto (objetivo pendiente de #67): primera firma en los 30 días siguientes al primer lead | bool | no | resultado | `dias_hasta_firma <= 30` |
| `firmo` | Ha firmado alguna vez en la extracción (definición de negocio de `funnel_cliente`) | bool | no | resultado | `bool_or(firmado)` de `silver.contratos` por cliente; `false` si no hay contratos |
| `dias_hasta_firma` | Días del primer lead a la primera firma | entero | sí | resultado | `f_primera_firma − f_primer_lead`; **nulo si es negativo** (81 contratos con firma anterior al lead) |
| `producto` | Producto del primer contrato firmado | texto | sí (si no firmó) | resultado | contrato con menor `f_primera_firma` |
| `preventa_ganada`, `venta_ganada` | Superó la preventa / la venta | bool | sí | resultado | `silver.funnel_cliente` |
| `n_oportunidades` | Oportunidades abiertas en toda la extracción | entero | no | resultado | `count(*)` de `silver.oportunidades` por cliente |

Los campos *tras oportunidad* sirven para un segundo modelo que puntúe al cliente cuando ya tiene oportunidad
(~4.700 con deuda detallada), no para puntuar el lead al entrar.

### 6.2 `gold.conversion_fuente`

- **Granularidad:** una fila por `(grupo_fuente, subgrupo_fuente, familia_fuente, canal)`. Es el nivel en que el
  negocio compara fuentes; el detalle por cliente ya está en `cliente_modelo`.
- **Clave:** esas cuatro columnas. Los nulos se sustituyen por `'sin_subgrupo'` o `'desconocido'` al generarla, porque
  una clave no puede ser nula.
- **Tasas sin censura:** se calculan solo sobre los clientes con `observacion_completa`; si no, las fuentes con
  clientes recientes parecerían convertir menos.

| Campo | Significado | Tipo | Origen / fórmula |
|---|---|---|---|
| `grupo_fuente`, `subgrupo_fuente`, `familia_fuente`, `canal` | Origen del cliente | texto | `gold.cliente_modelo` |
| `clientes` | Todos los clientes de ese origen | entero | `count(*)` |
| `clientes_evaluables` | Los que tienen observación completa | entero | `count(*) filter (where observacion_completa)` |
| `clientes_con_oportunidad` | Evaluables que llegaron a oportunidad | entero | `count(*) filter (where observacion_completa and tiene_oportunidad)` |
| `clientes_firmaron_30d` | Evaluables que firmaron en 30 días | entero | `count(*) filter (where observacion_completa and firmo_30d)` |
| `tasa_oportunidad`, `tasa_firma_30d` | Proporción (0–1) sobre `clientes_evaluables`; nula si es 0 | numérico | cociente |
| `muestra_pequena` | Menos de 100 evaluables: la tasa no es fiable | bool | `clientes_evaluables < 100` |

### 6.3 `gold.llamadas_hora_dia`

- **Granularidad:** una fila por `(dia_semana, hora_local, sentido)`. Se usan `hora_local` y `dia_semana` (reales) y
  nunca `inicio`, que está desplazado.
- **Clave:** `(dia_semana, hora_local, sentido)`.

| Campo | Significado | Tipo | Origen / fórmula |
|---|---|---|---|
| `dia_semana`, `hora_local` | Día ISO (1–7) y hora (0–23) | entero | `silver.llamadas` |
| `sentido` | `entrante` o `saliente` | texto | `silver.llamadas` |
| `llamadas` | Llamadas en esa franja | entero | `count(*)` |
| `contestadas` | Llamadas con resultado `answered` o `done` | entero | `count(*) filter (where resultado in ('answered','done'))` |
| `tasa_contacto` | `contestadas / llamadas` (0–1) | numérico | cociente |
| `seg_conversacion` | Segundos totales en llamadas contestadas | numérico | `sum(duracion_seg)` de las contestadas |
| `muestra_pequena` | Menos de 100 llamadas en la franja: la tasa no es fiable | bool | `llamadas < 100` |

> **Condiciones para quien consuma esta tabla:** incluye las llamadas de clientes que nunca fueron lead. `done` solo aparece en entrantes, así que la tasa de contacto de
> las entrantes es 100 % por construcción. Las comparaciones de contacto deben hacerse sobre `sentido = 'saliente'`.

## 7. Tipos de datos y restricciones

| Tipo | Se usa para | Por qué |
|---|---|---|
| `TEXT` | Identificadores (`C000123`, `O…`) y categorías | Los ID son códigos anónimos, no números: operar con ellos no tiene sentido. |
| `INTEGER`, `SMALLINT` | Recuentos, hora (0–23) y día (1–7) | Valores enteros pequeños. |
| `NUMERIC` | Importes, duraciones, tasas | Exacto, sin los errores de redondeo de `FLOAT`. |
| `TIMESTAMP` | Fechas y horas | Sin zona horaria: las fechas están desplazadas y no son reales. |
| `BOOLEAN` | `firmo` y marcas de calidad (`fuera_funnel`, `sin_contrato`…) | Sí/no explícito. |
| `BIGSERIAL` | Claves artificiales (`deuda_pk`, `liq_pk`, `mov_pk`, `llamada_pk`) | Tablas sin identificador natural fiable. |

| Restricción | Dónde | Qué garantiza |
|---|---|---|
| `PRIMARY KEY` | Todas las tablas | Una fila = una unidad del grano; sin duplicados. En gold, la clave es el grano (§6). |
| `FOREIGN KEY` | `leads → funnel_cliente`; `gold.cliente_modelo → funnel_cliente` | Solo donde silver garantiza que no hay huérfanos (§3). |
| `UNIQUE` | `leads (cliente_id, fecha)` | Un solo lead por cliente y fecha, la regla de limpieza de silver. |
| `NOT NULL` | Claves, `firmo`, `n_leads`, recuentos de gold | Campos sin los que la fila no tiene sentido. |
| `CHECK` de rango | Gold: `hora_local` 0–23, `dia_semana` 1–7, tasas 0–1, recuentos ≥ 0, `producto` en su catálogo | Rechaza valores imposibles al generar gold. |
| `CHECK` entre columnas | Gold: `contestadas ≤ llamadas`; `firmo_30d` implica `firmo`; `tiene_oportunidad` ⇔ `n_oportunidades > 0`; `dias_hasta_firma` solo si firmó | Rechaza filas internamente incoherentes. Probadas: los 7 casos imposibles de prueba se rechazan. |
| `DEFAULT` | `subgrupo_fuente = 'sin_subgrupo'` | La clave de `conversion_fuente` no admite nulos. |

## 8. Decisiones de diseño y normalización

- **Silver sigue el modelo de las fuentes.** Una tabla por entidad (cliente, lead, oportunidad, contrato, deuda,
  liquidación, movimiento, llamada), cada una con su clave. Es un diseño normalizado: un dato se guarda en un solo
  sitio y las relaciones van por identificadores.
- **Gold se desnormaliza a propósito.** `cliente_modelo` repite los atributos de origen en cada cliente y trae ya
  calculadas las agregaciones de llamadas y contratos, porque el modelo y el análisis necesitan una tabla plana y
  evitar uniones repetidas (que son la fuente de filas duplicadas).
- **Ventana fija y horizonte fijo en `cliente_modelo`.** Es la decisión que más condiciona el modelo: evita la fuga
  de información y la censura (§6.1). A cambio, se pierde lo que ocurre después del día 7 como predictor.
- **Tres tablas gold, no una ni más.** Hay tres usos con tres granularidades distintas (cliente, origen, franja
  horaria); meterlas en una sola obligaría a repetir filas o a mezclar niveles. No se crean más por rutina.
- **No se separa `fuentes` como dimensión.** `grupo_fuente`, `familia_fuente` y `subgrupo_fuente` se repiten por
  lead, pero dependen de `fuente_id` y tienen pocos valores. Una tabla aparte añadiría una unión en cada consulta sin
  ganar nada en este volumen. Si las fuentes crecieran o cambiaran de clasificación, sería lo primero que se separaría.
- **No se incluyen `agentes` ni `asignaciones`.** `agente_id` aparece en llamadas y oportunidades, pero ninguno de
  los tres usos de gold lo necesita todavía. Se añadirá cuando se analice el rendimiento por agente.
- **Silver relacional sin claves foráneas forzadas** donde hay filas sin correspondencia; las marcas de calidad
  (`fuera_funnel`, `sin_contrato`, `deuda_id_repetido`…) permiten decidir en cada análisis. Es coherente con el
  criterio del proyecto: no eliminar en silencio.
- **No hay `gold.cobros_contrato`** todavía: el 87 % de los movimientos (5.608 de 6.464) no trae `contrato_id`; hasta
  decidir cómo enlazar por `cliente_id` sin multiplicar filas sería inexacta.

## 9. Cobertura y actualización

- **Cobertura:** una única extracción de unas 11 semanas. No sirve para estacionalidad ni para bajas a largo plazo.
- **Actualización diseñada:** regenerar gold completo desde silver cuando cambie silver. **Implementada:** carga
  manual única; no hay actualización automática.
- **Importes y fechas:** importes multiplicados por un factor desconocido y fechas desplazadas; se interpretan
  ratios, porcentajes y duraciones, no euros ni fechas de calendario.

## 10. Limitaciones conocidas

| Limitación | Efecto | Cómo se mitiga |
|---|---|---|
| Fechas desplazadas por la anonimización | Si `llamadas.inicio` y `funnel_cliente.f_primer_lead` no se desplazaron igual, las métricas de la ventana de 7 días son erróneas | Comprobar antes de usar gold (§11) |
| Solo 11 semanas | Sin estacionalidad; con horizonte de 30 días, solo los clientes de las ~7 primeras semanas son evaluables | `observacion_completa` y tasas sobre evaluables |
| Deuda tomada de `funnel_cliente`, no del detalle | No se puede reconstruir en SQL ni auditar la regla de «oportunidad más completa» | Pendiente de decidir qué fila vale en los `deuda_id` repetidos |
| Silver sin claves foráneas en 6 de 8 tablas | Una unión mal hecha (p. ej. `deudas` con `liquidaciones` por `deuda_id`) multiplica filas sin error | Documentado en §5; las uniones de gold agregan antes de unir |
| Sin cobros, liquidaciones ni agentes en gold | No se analizan bajas, coste por canal ni rendimiento por agente | Fuera del alcance de esta actividad (§8) |
| Columnas y tipos de silver deducidos del notebook 05 | El script puede no coincidir con los CSV reales | Comparar con las cabeceras al generar silver (§11) |
| `CHECK` estrictos en gold | Un valor fuera de rango en silver detiene la generación | Preferible a cargar datos incoherentes: el error señala el problema |

## 11. Pendiente de validar

- **Desplazamiento de fechas:** recalcular el tiempo hasta la primera llamada con `llamadas.inicio` y compararlo con
  `funnel_cliente.min_hasta_primera_llamada`, que se calculó en origen con las fechas reales. Si no coinciden, la
  ventana de 7 días no es válida.
- **Dónde vive gold (#64):** local o esquema con escritura en Supabase, de forma que el profesor pueda inspeccionarlo.
- **Indicador objetivo (#67):** firmado frente a firmado y pagado. Gold llevará las dos columnas; el horizonte de
  30 días se aplicará al que se elija.
- **Ventana y horizonte:** fijar los 7 y 30 días con la distribución de `dias_hasta_firma`.
- **Huérfanos de `deudas.opp_id`:** contar cuántas deudas no tienen oportunidad; si son 0, se puede declarar la FK.
- **Columnas de silver:** comparar las cabeceras de `data/silver/*.csv` con `01_crear_tablas.sql`; tipo exacto de
  `es_nueva` y `penalizacion` (en el script son texto).
- **Deudas repetidas:** qué fila vale en los `deuda_id` repetidos (decisión de equipo).
