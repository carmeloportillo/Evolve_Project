# Datos del proyecto

Los datos **no se guardan en el repositorio**. Proceden de una empresa real, están anonimizados y se leen
desde una base de datos PostgreSQL (Supabase) con un usuario de solo lectura. Esta carpeta solo contiene las
salidas locales que genera el código, y todas están excluidas de Git (`.gitignore`).

| Carpeta | Contenido | Cómo se genera |
|---|---|---|
| `raw/` | Copias locales de la muestra original, si alguien las necesita | Opcional: `cargar("<tabla>").to_csv(...)` |
| `processed/` | Resultados intermedios | Opcional |
| `silver/` | Un CSV limpio por tabla (`funnel_cliente.csv`, `leads.csv`, `oportunidades.csv`, `contratos.csv`, `deudas.csv`, `liquidaciones.csv`, `movimientos.csv`, `llamadas.csv`) | `notebooks/05_limpieza_silver.ipynb` |
| *(base PostgreSQL local)* | Base `evolve_gold` con esquemas `silver` y `gold` (no se sube al repo) | `sql/01_crear_tablas.sql` + `python -m src.cargar_silver` + `sql/02_generar_gold.sql` |

## 1. Cómo obtener la muestra (bronze)

1. Pide a Carmelo tu usuario personal y su cadena de conexión. Se comparte **solo por privado**.
2. Copia `.env.example` a `.env` en la raíz del repositorio y pega la cadena en `EVOLVE_DB_URL` (sustituyendo `TUNOMBRE` y `CONTRASEÑA`).
3. Instala las dependencias: `python -m pip install -r requirements.txt`.
4. Lee cualquier tabla del esquema `evolve_anon`:

```python
from src.datos import cargar

leads = cargar("leads")
```

La muestra es una única extracción de unas 11 semanas. Las tablas de la base no se modifican: son la copia
original (bronze) con la que se compara el resultado limpio.

## 2. Cómo generar silver

Abre `notebooks/05_limpieza_silver.ipynb` con el kernel de la `.venv` (Python 3.12) y ejecuta *Run All*.
El notebook carga bronze, aplica las reglas de limpieza de los EDA, valida el resultado y, solo si las
validaciones pasan, escribe los CSV en `data/silver/`. Volver a ejecutarlo los sobrescribe.

## 3. Base de datos y capa gold (Actividad 2)

La capa gold se materializa en una base **PostgreSQL local** (propuesta de #64: los
usuarios del equipo solo pueden leer `evolve_anon` en Supabase y el profesor debe
poder inspeccionar la base). No se sube la base ni el `.env` al repositorio.

### Requisitos

- PostgreSQL instalado localmente (o un servidor PostgreSQL accesible).
- Dependencias Python: `python -m pip install -r requirements.txt`.
- `.env` con `GOLD_DB_URL` (ver `.env.example`). Ejemplo local:
  `GOLD_DB_URL=postgresql://postgres:CONTRASE?A@localhost:5432/evolve_gold`
- CSVs de silver generados en `data/silver/` (paso 1).

### Orden de ejecuci?n (reconstruir desde cero)

1. **Generar silver** (entrada): ejecutar `notebooks/05_limpieza_silver.ipynb`
   completo (*Run All*). Escribe los 8 CSV en `data/silver/`.
2. **Crear la base vac?a** (una vez):
   - `createdb evolve_gold` (o crearla desde pgAdmin).
3. **Crear esquemas y tablas**:
   - Opci?n A (recomendada, todo en un paso con la carga): ir al paso 4 con `--crear-tablas`.
   - Opci?n B (solo SQL): `psql -d evolve_gold -f sql/01_crear_tablas.sql`
4. **Cargar silver** (repetible, sin duplicados):
   - `python -m src.cargar_silver --crear-tablas --dir data/silver`
   - El script lee `GOLD_DB_URL` de `.env`, ejecuta `01_crear_tablas.sql` (si se pide),
     vac?a las tablas silver (`TRUNCATE ... CASCADE`) y copia los CSV con `COPY`.
     La carga corre en una transacci?n: si falla, no queda estado a medias.
   - Para recargar solo una tabla: `--tablas oportunidades` (?til en desarrollo; para
     regenerar gold vuelve a cargar todo).
5. **Generar gold** (transformaciones SQL):
   - `psql -d evolve_gold -f sql/02_generar_gold.sql`
   - Repuebla `gold.cliente_modelo`, `gold.conversion_fuente` y
     `gold.llamadas_hora_dia` dentro de una transacci?n (`TRUNCATE` + `INSERT ... SELECT`).
6. **Comprobar** (opcional, recomendado): ejecutar las consultas de comprobaci?n del
   final de `sql/02_generar_gold.sql` y/o `sql/03_validar_gold.sql` cuando exista.

### C?mo repetir la carga sin duplicados

- `sql/01_crear_tablas.sql` hace `DROP TABLE IF EXISTS ...` y recrea: deja la base limpia.
- `python -m src.cargar_silver` hace `TRUNCATE TABLE silver.* CASCADE` antes de copiar,
  dentro de una transacci?n. Ejecutarlo dos veces produce el mismo resultado (mismos
  recuentos), no duplica filas.
- `sql/02_generar_gold.sql` hace `TRUNCATE TABLE gold.*` + `INSERT ... SELECT` en una
  transacci?n: gold se regenera completo a partir de silver.
- Las claves primarias/?nicas (`cliente_id`, `lead_id`, `opp_id`, `contrato_id`,
  `UNIQUE (cliente_id, fecha)`, `*_pk`) impiden duplicados si se cargara por error.

### Notas

- `01_crear_tablas.sql` define los tipos seg?n los CSV reales de silver. Las columnas
  `*_pk` son artificiales y no van en los CSV: el cargador las omite y PostgreSQL las
  genera.
- Las transformaciones de negocio (ventana 7 d?as, horizonte 30 d?as, agregaciones,
  tasas, reglas de no correspondencia) est?n en SQL (`02_generar_gold.sql`), no en Python.
- `GOLD_DB_URL` y la base local no se versionan.

## 4. Variables principales

La tabla principal es `funnel_cliente`: una fila por cliente (teléfono anonimizado que ha entrado al menos una
vez como lead).

| Variable | Significado |
|---|---|
| `firmo` | **Variable objetivo**: el cliente tiene al menos un contrato con fecha de firma |
| `fuente_id`, `familia_fuente`, `grupo_fuente`, `subgrupo_fuente`, `canal` | Origen del primer lead |
| `hora_local`, `dia_semana` | Hora y día del primer lead (reales) |
| `n_leads` | Veces que el cliente ha entrado como lead |
| `n_llamadas`, `n_salientes`, `n_contestadas`, `seg_conversacion` | Actividad de llamadas desde el primer lead |
| `min_hasta_primera_llamada`, `min_hasta_primer_contacto` | Rapidez de la primera llamada y del primer contacto |
| `deuda_total`, `n_acreedores`, `n_tipos_deuda`, `deuda_tarjetas`, `deuda_microcreditos`, `tiene_deuda_publica` | Deuda declarada; vacía si el cliente no llegó a oportunidad |

El diccionario completo de todas las tablas, sus relaciones y las notas de anonimización están en
[`docs/datos.md`](../docs/datos.md).

## 4. Precauciones

- Los importes están multiplicados por un factor desconocido y las fechas desplazadas: usa ratios,
  porcentajes y duraciones.
- No subas a Git el `.env`, extracciones ni ficheros de `data/`.
- No intentes reidentificar personas.
