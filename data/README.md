# Datos del proyecto

Los datos **no se guardan en el repositorio**. Proceden de una empresa real, están anonimizados y se leen
desde una base de datos PostgreSQL (Supabase) con un usuario de solo lectura. Esta carpeta solo contiene las
salidas locales que genera el código, y todas están excluidas de Git (`.gitignore`).

| Carpeta | Contenido | Cómo se genera |
|---|---|---|
| `raw/` | Copias locales de la muestra original, si alguien las necesita | Opcional: `cargar("<tabla>").to_csv(...)` |
| `processed/` | Resultados intermedios | Opcional |
| `silver/` | Un CSV limpio por tabla (`funnel_cliente.csv`, `leads.csv`, `oportunidades.csv`, `contratos.csv`, `deudas.csv`, `liquidaciones.csv`, `movimientos.csv`, `llamadas.csv`) | `notebooks/05_limpieza_silver.ipynb` |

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

## 3. Variables principales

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
- No intentes reidentificar personas ni la empresa.
