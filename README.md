# Evolve_Project

Proyecto transversal (TFM) del Máster de Data Science e IA de Evolve, edición 2026–2027.
Un único repositorio que crece actividad a actividad, de la idea de producto a una solución ejecutable.

**Idea elegida (candidata):** eficiencia del embudo de ventas en una empresa de gestión de deudas, con datos
reales anonimizados. Variable objetivo: `firmo` (el cliente firma un contrato).

## Estado

**Fase actual:** Actividad 1 · Python: fuentes de datos, EDA y limpieza → silver.

| Actividad | Documento | Estado |
|---|---|---|
| 0 · Equipos, ideas y repositorio | [docs/entregas/00_ideas.md](docs/entregas/00_ideas.md) | Calificada |
| 1 · Python: fuentes, EDA y limpieza | [docs/entregas/01_python.md](docs/entregas/01_python.md) | Entrega 13/12/2026 |
| 2 · SQL: modelo de datos y capa gold | — | Pendiente |

**Por dónde empezar a revisar la Actividad 1:**
1. [docs/entregas/01_python.md](docs/entregas/01_python.md): documento central (fichas de fuentes, EDA,
   limpieza, antes/después y conclusión de viabilidad).
2. [data/README.md](data/README.md): cómo obtener la muestra y generar silver.
3. [docs/datos.md](docs/datos.md): diccionario de datos, relaciones y anonimización.
4. Los notebooks, en este orden:

| Notebook | Contenido | Autor |
|---|---|---|
| [00_environment_check](notebooks/00_environment_check.ipynb) | Comprueba que el kernel usa la `.venv` del proyecto | Equipo |
| [01_carga_datos](notebooks/01_carga_datos.ipynb) | Carga de datos y primer vistazo | Carmelo |
| [02_eda_leads_oportunidades](notebooks/02_eda_leads_oportunidades.ipynb) | EDA de leads y oportunidades | Antonio |
| [03_eda_llamadas](notebooks/03_eda_llamadas.ipynb) | EDA de llamadas | Eduardo |
| [04_eda_contratos_deudas](notebooks/04_eda_contratos_deudas.ipynb) | EDA de contratos, deudas y pagos | Daniel |
| [05_limpieza_silver](notebooks/05_limpieza_silver.ipynb) | Reglas de limpieza, validación y exportación a silver | Pamela |

`notebooks/01_python.ipynb` es un ejercicio previo con otro conjunto de datos (Excel local); no forma parte
del análisis de la Actividad 1.

## Cómo reproducir

Requisitos: **Python 3.12** y Git. Recomendado: Visual Studio Code con las extensiones de `.vscode/`.

```bash
# 1. Clonar
git clone https://github.com/carmeloportillo/Evolve_Project.git
cd Evolve_Project

# 2. Entorno virtual
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1

# 3. Dependencias
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt

# 4. Acceso a los datos: copiar la plantilla y pegar tu cadena de conexión
cp .env.example .env               # Windows: copy .env.example .env
```

5. Abre los notebooks en VS Code, elige el kernel de `.venv` y ejecuta *Run All*.
   El notebook `05_limpieza_silver` escribe un CSV por tabla en `data/silver/`.

**Acceso a los datos.** Los datos están en una base PostgreSQL (Supabase), esquema `evolve_anon`, de solo
lectura. Cada persona tiene su propio usuario; la cadena de conexión se pide a Carmelo y se comparte solo
por privado. Nunca se sube al repositorio. Detalles en [data/README.md](data/README.md).

## Dependencias

| Fichero | Para qué | Instalar |
|---|---|---|
| [requirements.txt](requirements.txt) | Librerías del proyecto: análisis, gráficos, notebooks y acceso a la base de datos | `pip install -r requirements.txt` |
| [requirements-dev.txt](requirements-dev.txt) | Lo anterior más las herramientas de desarrollo (pytest, ruff) | `pip install -r requirements-dev.txt` |

Todas las versiones están fijadas (`paquete==x.y.z`) para que el entorno sea reproducible. Cada librería lleva
un comentario con su uso. Dependabot propone una actualización agrupada cada semana.

## Estructura

```
Evolve_Project/
├── data/                 # Salidas locales (no se suben): raw/, processed/, silver/ · ver data/README.md
├── docs/
│   ├── datos.md          # Diccionario de datos y anonimización
│   └── entregas/         # Un documento por actividad (00_ideas.md, 01_python.md…)
├── models/               # Modelos entrenados (no se suben)
├── notebooks/            # NN_descripcion.ipynb, en orden de ejecución
├── panel/                # Web de seguimiento del equipo, con acceso de Google
├── reports/figures/      # Gráficos generados (no se suben)
├── src/                  # Código reutilizable (src/datos.py: acceso a la base de datos)
├── tests/                # Tests con pytest
├── supabase/functions/   # Comandos de Evo en Slack (evo-slack)
├── .env.example          # Plantilla de la conexión a la base de datos
├── requirements.txt      # Dependencias del proyecto
├── requirements-dev.txt  # + herramientas de desarrollo
├── pyproject.toml        # Configuración de ruff y pytest
├── CONTRIBUTING.md       # Cómo colaborar
└── SECURITY.md           # Política de seguridad
```

## Convenciones

- **Entregas:** `docs/entregas/NN_nombre.md`, numeradas por actividad.
- **Notebooks:** `notebooks/NN_descripcion.ipynb`. Deben ejecutarse de principio a fin sin pasos manuales.
- **Código reutilizable:** en `src/`, con tests en `tests/`.
- **Datos, modelos y figuras** se generan en local y no se suben a Git.
- **Nada de credenciales ni datos** en el repositorio: `.env` está en `.gitignore`.

## Calidad y flujo de trabajo

```bash
python -m pytest -v               # tests
python -m ruff check src tests    # estilo
```

Cada cambio va en una rama y entra en `main` por Pull Request con la revisión de un compañero, los checks en
verde (tests, ruff y CodeQL) y commits firmados. Detalles en [CONTRIBUTING.md](CONTRIBUTING.md) y
[SECURITY.md](SECURITY.md).

**Evo**, el bot del equipo en Slack, asigna el revisor de cada PR y avisa de revisiones, entregas y
novedades del repo. Qué hace y cómo cambiarlo: [.github/evo/README.md](.github/evo/README.md).

## Equipo

| Miembro | GitHub |
|---|---|
| Antonio Pérez Galán | [@Antoino1997](https://github.com/Antoino1997) |
| Eduardo Ginés de la Presa | [@EduardDGP](https://github.com/EduardDGP) |
| Carmelo Portillo Herrera | [@carmeloportillo](https://github.com/carmeloportillo) |
| Daniel Calvo Jiménez | [@DanielCJ-27-03](https://github.com/DanielCJ-27-03) |
| Pamela Pineda Domínguez | [@pamela-pineda](https://github.com/pamela-pineda) |

## Licencia

Sin licencia por ahora. Los datos no se pueden reutilizar ni redistribuir fuera de este proyecto.
