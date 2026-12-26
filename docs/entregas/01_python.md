# TFM1 · Actividad 1 — Python: fuentes, EDA y limpieza

**Equipo:** Antonio Pérez · Carmelo Portillo · Daniel Calvo · Eduardo Ginés · Pamela Pineda
**Idea trabajada:** Idea 1 — eficiencia del embudo de ventas en una empresa de gestión de deudas
(ver [`00_ideas.md`](00_ideas.md)). Variable objetivo candidata: `firmo` (el cliente firma contrato).

Este documento resume la entrega. El detalle, el código y las figuras están en los notebooks enlazados;
todos se ejecutan de principio a fin con el entorno del repositorio (ver [README](../../README.md)).

| Bloque | Responsable | Notebook / documento | Issue / PR |
|---|---|---|---|
| Fichas de fuentes, privacidad y documento de entrega | Carmelo | este documento · [`docs/datos.md`](../datos.md) | #40 |
| Carga de datos y primer vistazo | Carmelo | [`01_carga_datos.ipynb`](../../notebooks/01_carga_datos.ipynb) | #38 |
| EDA de leads y oportunidades | Antonio | [`02_eda_leads_oportunidades.ipynb`](../../notebooks/02_eda_leads_oportunidades.ipynb) | #41 · PR #48 |
| EDA de llamadas | Eduardo | [`03_eda_llamadas.ipynb`](../../notebooks/03_eda_llamadas.ipynb) | #42 · PR #46 |
| EDA de contratos, deudas y pagos | Daniel | [`04_eda_contratos_deudas.ipynb`](../../notebooks/04_eda_contratos_deudas.ipynb) | #44 · PR #47 |
| Limpieza → silver, validación y antes/después | Pamela | [`05_limpieza_silver.ipynb`](../../notebooks/05_limpieza_silver.ipynb) | #43 · PR #50 |

---

## 1. Fichas de las fuentes

Todas las fuentes proceden de los sistemas internos de una empresa real de gestión de deudas. Los datos se
extrajeron y **anonimizaron dentro de la empresa** antes de compartirse, y se publican al equipo en una base de
datos PostgreSQL (Supabase), esquema `evolve_anon`, con un usuario de **solo lectura**. El diccionario completo
está en [`docs/datos.md`](../datos.md) y las instrucciones para obtener la muestra y generar silver, en
[`data/README.md`](../../data/README.md).

**Comunes a todas las fuentes**

- **Acceso:** `from src.datos import cargar` con la cadena `EVOLVE_DB_URL` en un `.env` local (se comparte solo
  por privado; nunca en el repositorio).
- **Condiciones de uso:** uso académico autorizado por la empresa, limitado a este proyecto. No se publican
  extracciones en el repositorio (`data/` está en `.gitignore`) ni se intenta reidentificar personas.
- **Cobertura y frecuencia:** una única extracción de unas **11 semanas** (otoño), hecha entre el 27 y el 30/11/2026
  y disponible para el equipo desde el 30/11 (PR #38). En origen los datos se registran en tiempo real, pero esta
  copia es una foto fija: sirve para analizar y entrenar, no para operar.
- **Anonimización:** IDs sustituidos (`C…`, `A01`, `O…`), importes multiplicados por un factor desconocido y
  fechas desplazadas un número desconocido de semanas. `hora_local` y `dia_semana` son reales.
  Solo se interpretan ratios, porcentajes y duraciones.

| Fuente (sistema) | Tablas | Granularidad | Volumen aprox. | Variables principales |
|---|---|---|---|---|
| CRM — captación | `leads`, `funnel_cliente` | un evento de entrada / un cliente | 102.496 leads · 54.448 clientes | fuente, familia, canal, hora, `es_nueva`, `firmo` |
| CRM — comercial | `oportunidades`, `asignaciones`, `agentes`, `agentes_roles` | una oportunidad | 25.912 oportunidades | departamento, etapa, resultado, motivo, agente |
| Centralita | `llamadas` | una llamada | 413.640 llamadas | sentido, duración, resultado, tipo de línea, hora |
| Contratación | `contratos`, `deudas`, `liquidaciones` | un contrato / una deuda / un acuerdo | 3.019 contratos | producto, tarifa, cuotas, deuda declarada, descuento |
| Cobros y gasto | `movimientos` | un movimiento | 6.464 movimientos | concepto, estado, importe, campaña |

**Qué usamos para qué.** Para decidir a quién llamar solo sirve lo que se sabe **antes de la llamada** (fuente,
hora, día, leads y llamadas previas). La deuda declarada, las llamadas posteriores y la firma llegan después: se usan
para describir el embudo y medir el resultado, no para predecir. Falta un periodo más largo y la deuda antes de la
oportunidad (ver sección 4).

**Privacidad.** No hay nombres, teléfonos, comentarios libres ni historiales. Las entidades acreedoras con menos de
5 casos se agrupan en `E_OTRAS`. Los notebooks muestran solo recuentos y agregados, nunca identificadores
individuales.

## 2. EDA — principales hallazgos

**Leads y oportunidades** ([02](../../notebooks/02_eda_leads_oportunidades.ipynb))

- A nivel cliente, el 34,7 % llega a oportunidad y el 3,7 % firma. `firmo` (contrato firmado) y `won`
  (resultado del CRM) **no son lo mismo**: se fija `firmo` como resultado de negocio.
- El origen pesa: la base de leads del grupo sin reactivar (37.158 clientes) firma el 3,0 % y la reactivada
  (4.069) el 8,1 %; los afiliados (8.386) el 2,2 %, y las fuentes pagadas (Meta, Google, WhatsApp; 4.811) el 8,3 %.
- Los clientes que repiten como lead convierten más (4,8 % frente a 3,1 %).
- La oportunidad se crea rápido (mediana 5,1 h desde el lead). Los motivos de pérdida se reparten entre
  "no perfila" (47,6 %) y "perdido" (37,0 %).
- Hay perímetro legacy (2.182 oportunidades fuera del funnel) y oportunidades abiertas censuradas: se marcan,
  no se eliminan.

**Llamadas** ([03](../../notebooks/03_eda_llamadas.ipynb))

- El 95,6 % de las llamadas son salientes; la tasa de contacto real en salientes es del 15,6 %.
- Solo el 0,51 % de las filas tiene alguna incidencia (duplicados, contestadas con duración 0).
- `tipo_linea` está vacío en el 38,7 % de las llamadas: limitación a documentar.
- Las fechas de `inicio` están desplazadas; los patrones horarios se analizan con `hora_local` y `dia_semana`.

**Contratos, deudas y pagos** ([04](../../notebooks/04_eda_contratos_deudas.ipynb))

- Los 217 contratos sin cuotas son reclamaciones: ausencia estructural, no dato perdido.
- `tarifa` falta en el 95,8 % de los contratos; el 56 % de las liquidaciones no enlaza con deuda ni oportunidad.
- Hay duplicados exactos en deudas (31) y movimientos (80), y 697 `deuda_id` repetidos con valores distintos.
- Importes negativos y fechas incoherentes (firma antes del envío) se marcan para revisión.

**Errores de la anonimización detectados y corregidos en el origen (12/12/2026)**

Al cruzar los resultados de los EDA con las tablas de detalle se detectaron dos errores introducidos al preparar
los datos anonimizados (no en los sistemas de la empresa). Se corrigieron en la base de datos, con copia de
seguridad de los valores anteriores:

| Problema | Cómo se detectó | Corrección |
|---|---|---|
| En `funnel_cliente`, la deuda ausente se guardó con el valor de tope (`deuda_total = 100000`, `n_acreedores = 8`, también tarjetas y microcréditos) en 49.784 clientes sin ninguna deuda registrada | La correlación con `firmo` era anormalmente alta (−0,65) y no había filas en `deudas` para esos clientes | Ausencia → nulo; tipo de deuda ausente en clientes con deuda → 0. Solo 28 clientes están en el tope real |
| Las tres fuentes de la base de leads adquirida a una empresa vinculada (F09, F13, F16; el 69 % de los leads) estaban agrupadas como `afiliado` | Revisión con el negocio del significado de cada fuente | Nueva clasificación `grupo_fuente` (`base_grupo`, `pagada_gestionada`, `comercial`, `propia`) y `subgrupo_fuente` (`bruta`, `reactivada`) |

Las cifras por origen de este documento y del notebook 02 ya usan la clasificación corregida.

## 3. Limpieza → silver

El pipeline está en [`05_limpieza_silver.ipynb`](../../notebooks/05_limpieza_silver.ipynb). Criterio común:
**no imputar, no sobrescribir el CRM y no eliminar en silencio**. Solo se eliminan duplicados exactos; el resto de
problemas se conserva con una columna de marca (`True`/`False`) para que cada análisis decida.

- Se eliminan 28 leads, 31 deudas y 1.534 llamadas duplicados.
- Se marcan, entre otros: incoherencias etapa/resultado, oportunidades legacy, contestadas con duración 0,
  importes negativos y fechas de firma anteriores al envío.
- Si las validaciones pasan, se exporta un CSV por tabla a `data/silver/` (no se sube al repositorio).

**Antes / después.** La sección 6 del notebook compara filas, nulos y duplicados por tabla y cuenta las filas
marcadas por cada regla, y comprueba que las cifras coinciden con las de los EDA.

## 4. Conclusión de viabilidad

Los datos **sirven** para el objetivo de la Idea 1: describir el embudo y modelar la probabilidad de firma
(`firmo`). Hay volumen suficiente (54.448 clientes, unos 2.000 con firma) y variables de origen, contacto y deuda.

**Limitaciones que condicionan las siguientes actividades**

- Ventana de 11 semanas: no permite estacionalidad ni estudiar bajas a largo plazo.
- Solo 4.664 clientes tienen la deuda detallada (los que llegan a oportunidad): sirve para un modelo a partir de
  la oportunidad, no para puntuar el lead al entrar.
- Las métricas de llamadas de `funnel_cliente` incluyen llamadas posteriores a la firma; para predecir `firmo`
  hay que recalcularlas solo con las llamadas anteriores a ella.
- Atribución parcial: la venta se enlaza con el lead a través de su preventa.
- Las diferencias por fuente, hora o agente son asociaciones, no efectos causales.

**Pendiente para la Actividad 2:** decidir qué fila vale en los `deuda_id` repetidos, cómo enlazar cobros sin
contrato y fijar la idea definitiva en `docs/proyecto.md` y `docs/decisiones.md` (#8).
