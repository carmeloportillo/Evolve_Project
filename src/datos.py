"""Acceso a los datos anonimizados del proyecto (Supabase, esquema ``evolve_anon``).

Uso rápido::

    from src.datos import cargar

    funnel = cargar("funnel_cliente")
    llamadas = cargar("llamadas", columnas=["cliente_id", "inicio", "resultado"])

La cadena de conexión se lee de la variable ``EVOLVE_DB_URL`` del archivo ``.env``
(ver ``.env.example``). Nunca la escribas en el código ni en un notebook.
"""

from __future__ import annotations

import os
from functools import lru_cache

ESQUEMA = "evolve_anon"

TABLAS = (
    "funnel_cliente",
    "leads",
    "oportunidades",
    "deudas",
    "contratos",
    "llamadas",
    "liquidaciones",
    "movimientos",
    "asignaciones",
    "agentes",
    "agentes_roles",
)


def normalizar_url(url: str) -> str:
    """Adapta la URI que da Supabase al formato que espera SQLAlchemy con psycopg 3."""
    url = url.strip()
    for prefijo in ("postgresql://", "postgres://"):
        if url.startswith(prefijo):
            return "postgresql+psycopg://" + url[len(prefijo) :]
    return url


def leer_url() -> str:
    """Devuelve la cadena de conexión de ``EVOLVE_DB_URL`` (cargando ``.env``)."""
    try:
        from dotenv import find_dotenv, load_dotenv

        # Busca .env desde la carpeta actual hacia arriba (sirve también en notebooks/)
        load_dotenv(find_dotenv(usecwd=True))
    except ImportError:  # python-dotenv es opcional si la variable ya está definida
        pass

    url = os.getenv("EVOLVE_DB_URL", "").strip()
    if not url:
        raise RuntimeError(
            "Falta EVOLVE_DB_URL. Copia .env.example a .env y pega la cadena "
            "de conexión que te han pasado por privado."
        )
    return normalizar_url(url)


@lru_cache(maxsize=1)
def motor():
    """Motor de SQLAlchemy reutilizable (se crea una sola vez por sesión)."""
    from sqlalchemy import create_engine

    return create_engine(leer_url(), pool_pre_ping=True)


def _validar_tabla(tabla: str) -> str:
    if tabla not in TABLAS:
        raise ValueError(
            f"Tabla desconocida: {tabla!r}. Disponibles: {', '.join(TABLAS)}"
        )
    return tabla


def _validar_columnas(columnas: list[str]) -> list[str]:
    for col in columnas:
        if not col.replace("_", "").isalnum():
            raise ValueError(f"Nombre de columna no válido: {col!r}")
    return columnas


def sql_cargar(
    tabla: str, columnas: list[str] | None = None, limite: int | None = None
) -> str:
    """Construye la consulta SELECT para una tabla del esquema anonimizado."""
    _validar_tabla(tabla)
    cols = ", ".join(f'"{c}"' for c in _validar_columnas(columnas)) if columnas else "*"
    sql = f'select {cols} from {ESQUEMA}."{tabla}"'
    if limite is not None:
        sql += f" limit {int(limite)}"
    return sql


def cargar(tabla: str, columnas: list[str] | None = None, limite: int | None = None):
    """Carga una tabla del esquema ``evolve_anon`` en un DataFrame de pandas.

    Args:
        tabla: una de ``TABLAS`` (por ejemplo ``"funnel_cliente"``).
        columnas: lista de columnas a traer; por defecto, todas.
        limite: número máximo de filas (útil para probar con ``llamadas``).
    """
    import pandas as pd

    return pd.read_sql(sql_cargar(tabla, columnas, limite), motor())


def consulta(sql: str):
    """Ejecuta una consulta SQL de solo lectura y devuelve un DataFrame.

    Ejemplo::

        consulta(
            "select familia_fuente, avg(firmo::int) as conversion "
            "from evolve_anon.funnel_cliente group by 1"
        )
    """
    import pandas as pd

    return pd.read_sql(sql, motor())
