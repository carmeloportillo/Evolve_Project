# Evolve_Project

📊 Data Science project focused on data analysis, exploratory data analysis (EDA), data visualization, and machine learning to extract meaningful insights and support data-driven decision-making.

## Project members

| Member | GitHub |
|---|---|
| Antonio Pérez Galán | [@Antoino1997](https://github.com/Antoino1997) |
| Eduardo Ginés de la Presa | [@EduardDGP](https://github.com/EduardDGP) |
| Carmelo Portillo Herrera | [@carmeloportillo](https://github.com/carmeloportillo) |
| Daniel Calvo Jiménez | [@DanielCJ-27-03](https://github.com/DanielCJ-27-03) |
| Pamela Pineda Domínguez | [@pamela-pineda](https://github.com/pamela-pineda) |

## Project status

**Phase:** TFM0 — project proposal. The team is evaluating three proposals before choosing one.

📄 Proposal sheet: [docs/entregas/00_ideas.md](docs/entregas/00_ideas.md)

| # | Proposal | Authors |
|---|---|---|
| 1 | Sales funnel and process efficiency in a debt management company | Carmelo |
| 2 | Predictive maintenance of bearings through anomaly detection | Antonio, Pamela |
| 3 | Bank fraud detection with AI | Daniel, Eduardo |

## Project Objectives

- Explore and analyze datasets.
- Perform exploratory data analysis (EDA).
- Create meaningful data visualizations.
- Develop and evaluate machine learning models when appropriate.
- Promote reproducible analysis and collaborative development.

## Project Structure

    Evolve_Project/
    ├── .github/
    │   ├── ISSUE_TEMPLATE/
    │   ├── workflows/
    │   ├── dependabot.yml
    │   └── pull_request_template.md
    ├── .vscode/
    ├── data/
    │   ├── raw/
    │   └── processed/
    ├── docs/
    │   └── entregas/
    ├── notebooks/
    ├── src/
    ├── tests/
    ├── .gitignore
    ├── CONTRIBUTING.md
    ├── pyproject.toml
    ├── requirements.txt
    ├── SECURITY.md
    └── README.md

`docs/entregas/` contains the deliverables for the master's programme (e.g. [`00_ideas.md`](docs/entregas/00_ideas.md) with the project proposals).

## Requirements

- Python 3.12
- Git
- Visual Studio Code (recommended)

## Installation

### 1. Clone the repository

    git clone https://github.com/carmeloportillo/Evolve_Project.git
    cd Evolve_Project

### 2. Create a virtual environment

macOS/Linux:

    python3.12 -m venv .venv
    source .venv/bin/activate

Windows PowerShell:

    py -3.12 -m venv .venv
    .venv\Scripts\Activate.ps1

### 3. Install dependencies

    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt

## Development

### Run tests

    python -m pytest -v

### Check code style

    python -m ruff check src tests

### Work with notebooks

Jupyter notebooks are stored in `notebooks/`. Open them in Visual Studio Code and select the Python interpreter from the project's `.venv` environment.

## Project Data (Idea 1)

The anonymised dataset lives in a read-only PostgreSQL database (Supabase, schema `evolve_anon`).

1. Ask Carmelo for the connection string (shared **privately only**, never in the repo).
2. Copy `.env.example` to `.env` and paste it into `EVOLVE_DB_URL`.
3. Load data from Python or a notebook:

```python
from src.datos import cargar

funnel = cargar("funnel_cliente")
```

See [docs/datos.md](docs/datos.md) for the data dictionary, table relationships and anonymisation notes,
and `notebooks/01_carga_datos.ipynb` for a first look.

## Data Management

- `data/raw/` is intended for original, unmodified datasets.
- `data/processed/` is intended for cleaned or transformed datasets.
- Do not commit confidential, personal, or sensitive data.
- Large datasets should be shared through an approved storage solution rather than Git.

## Collaboration Workflow

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full contribution guidelines.

1. Synchronize your local `main` branch.
2. Create a descriptive branch for your task.
3. Make your changes and run the relevant checks.
4. Commit your work with a clear message.
5. Push your branch to GitHub.
6. Open a Pull Request targeting `main`.
7. Request a review from a teammate.
8. Merge only after the required approval and checks have passed.

Example:

    git switch main
    git pull origin main
    git switch -c feature/short-description

## Continuous Integration and Security

GitHub Actions runs automated checks for pull requests and pushes to `main`. The repository also uses CodeQL for code security analysis and Dependabot for dependency update proposals.

See [SECURITY.md](SECURITY.md) for the project's security policy.

## License

No license has been specified yet. Check the repository for licensing information before reusing or redistributing its contents.
