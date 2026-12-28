"""Carga los CSV de ``data/silver/`` en la base PostgreSQL de gold.

Uso::

    python -m src.cargar_silver --crear-tablas

Lee la conexión de ``GOLD_DB_URL`` (o ``--db-url``). Nunca escribas la URL en
el código ni en el repo: defínela en ``.env`` (ver ``.env.example``).

La carga es repetible: vacía las tablas silver y las vuelve a cargar en una
transacción. Si algo falla, no se confirma ningún cambio.
"""

from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path

from dotenv import find_dotenv, load_dotenv

# Orden de carga: primero las tablas referenciadas por claves foráneas.
TABLAS_SILVER = (
    "funnel_cliente",
    "leads",
    "oportunidades",
    "contratos",
    "deudas",
    "liquidaciones",
    "movimientos",
    "llamadas",
)

# Tablas con clave artificial (*_pk): la columna no viene en el CSV.
CLAVE_ARTIFICIAL = {
    "deudas": "deuda_pk",
    "liquidaciones": "liq_pk",
    "movimientos": "mov_pk",
    "llamadas": "llamada_pk",
}

RAIZ = Path(__file__).resolve().parents[1]
SQL_CREAR_TABLAS = RAIZ / "sql" / "01_crear_tablas.sql"


def leer_db_url(db_url: str | None = None) -> str:
    """Devuelve la URL de la BD gold desde argumento o ``GOLD_DB_URL``."""
    load_dotenv(find_dotenv(usecwd=True))
    url = (db_url or os.getenv("GOLD_DB_URL", "")).strip()
    if not url:
        raise RuntimeError(
            "Falta GOLD_DB_URL. Copia .env.example a .env y define la conexión "
            "a tu base PostgreSQL local (ej.: postgresql://postgres:...@localhost:5432/evolve_gold)."
        )
    return url


def normalizar_url(url: str) -> str:
    """Adapta la URI de Supabase/psql al formato de SQLAlchemy, si aplica."""
    url = url.strip()
    for prefijo in ("postgresql://", "postgres://"):
        if url.startswith(prefijo):
            return "postgresql+psycopg://" + url[len(prefijo) :]
    return url


def leer_cabecera(ruta: Path) -> list[str]:
    with ruta.open("r", encoding="utf-8-sig", newline="") as fichero:
        lector = csv.reader(fichero)
        try:
            return next(lector)
        except StopIteration as exc:
            raise ValueError(f"CSV vacío: {ruta}") from exc


def validar_csvs(directorio: Path, tablas: list[str]) -> dict[str, list[str]]:
    """Comprueba que los CSV existen y devuelve sus columnas."""
    columnas: dict[str, list[str]] = {}
    faltan = []
    for tabla in tablas:
        ruta = directorio / f"{tabla}.csv"
        if not ruta.exists():
            faltan.append(str(ruta))
            continue
        columnas[tabla] = leer_cabecera(ruta)
    if faltan:
        detalle = "\n - ".join(faltan)
        raise FileNotFoundError(
            "Faltan CSV de silver. Genera primero data/silver/*.csv con "
            "notebooks/05_limpieza_silver.ipynb.\n - " + detalle
        )
    return columnas


def ejecutar_sql(conexion, ruta_sql: Path) -> None:
    sql = ruta_sql.read_text(encoding="utf-8")
    with conexion.cursor() as cur:
        cur.execute(sql)


def truncar_silver(conexion, tablas: list[str]) -> None:
    # TRUNCATE vacía sin DROP: repetible y sin duplicados. CASCADE también
    # vacía gold.cliente_modelo (tiene FK a funnel_cliente); gold se regenera.
    nombres = ", ".join(f"silver.{t}" for t in tablas)
    with conexion.cursor() as cur:
        cur.execute(f"TRUNCATE TABLE {nombres} CASCADE")


def copiar_csv(conexion, tabla: str, ruta: Path, columnas: list[str]) -> int:
    cols = ", ".join(f'"{c}"' for c in columnas)
    sql = f'COPY silver."{tabla}" ({cols}) FROM STDIN WITH (FORMAT CSV, HEADER TRUE, ENCODING \'UTF8\')'
    with conexion.cursor() as cur:
        with cur.copy(sql) as copia, ruta.open("r", encoding="utf-8", newline="") as fichero:
            while True:
                bloque = fichero.read(1024 * 1024)
                if not bloque:
                    break
                copia.write(bloque)
        cur.execute(f'SELECT COUNT(*) FROM silver."{tabla}"')
        (filas,) = cur.fetchone()
    return int(filas)


def cargar_silver(
    db_url: str | None = None,
    directorio: Path | None = None,
    crear_tablas: bool = False,
    tablas: list[str] | None = None,
) -> dict[str, int]:
    """Carga los CSV de silver y devuelve el número de filas cargadas por tabla."""
    import psycopg

    directorio = Path(directorio) if directorio else RAIZ / "data" / "silver"
    tablas = list(tablas) if tablas else list(TABLAS_SILVER)
    desconocidas = [t for t in tablas if t not in TABLAS_SILVER]
    if desconocidas:
        raise ValueError(f"Tablas no válidas: {desconocidas}. Disponibles: {list(TABLAS_SILVER)}")

    columnas = validar_csvs(directorio, tablas)
    url = leer_db_url(db_url)

    filas_cargadas: dict[str, int] = {}
    with psycopg.connect(url) as conexion:
        with conexion.transaction():
            if crear_tablas:
                ejecutar_sql(conexion, SQL_CREAR_TABLAS)
            truncar_silver(conexion, tablas)
            for tabla in tablas:
                ruta = directorio / f"{tabla}.csv"
                cols = columnas[tabla]
                artificial = CLAVE_ARTIFICIAL.get(tabla)
                if artificial and artificial in cols:
                    cols = [c for c in cols if c != artificial]
                filas_cargadas[tabla] = copiar_csv(conexion, tabla, ruta, cols)

    return filas_cargadas


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Carga data/silver/*.csv en PostgreSQL (esquema silver).")
    parser.add_argument("--db-url", default=None, help="URL de PostgreSQL. Por defecto usa GOLD_DB_URL del entorno/.env.")
    parser.add_argument("--dir", default=str(RAIZ / "data" / "silver"), help="Carpeta con los CSV de silver.")
    parser.add_argument(
        "--crear-tablas",
        action="store_true",
        help=f"Ejecuta {SQL_CREAR_TABLAS.name} antes de cargar (recrea esquemas/tablas).",
    )
    parser.add_argument(
        "--tablas",
        default=None,
        help="Lista separada por comas de tablas a cargar. Por defecto carga todas.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = construir_parser()
    args = parser.parse_args(argv)
    tablas = [t.strip() for t in args.tablas.split(",") if t.strip()] if args.tablas else None
    filas = cargar_silver(
        db_url=args.db_url,
        directorio=Path(args.dir),
        crear_tablas=args.crear_tablas,
        tablas=tablas,
    )
    ancho = max(len(t) for t in filas)
    for tabla, n in filas.items():
        print(f"{tabla:<{ancho}}  {n:>8} filas")
    print("Carga de silver completada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
