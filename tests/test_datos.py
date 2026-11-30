import pytest

from src.datos import TABLAS, leer_url, normalizar_url, sql_cargar


def test_normalizar_url_supabase():
    url = "postgresql://user.ref:pw@host:5432/postgres"
    assert normalizar_url(url) == "postgresql+psycopg://user.ref:pw@host:5432/postgres"


def test_normalizar_url_postgres_corto():
    assert normalizar_url("postgres://u:p@h/db") == "postgresql+psycopg://u:p@h/db"


def test_normalizar_url_ya_normalizada():
    url = "postgresql+psycopg://u:p@h/db"
    assert normalizar_url(url) == url


def test_sql_cargar_todas_las_columnas():
    assert sql_cargar("funnel_cliente") == 'select * from evolve_anon."funnel_cliente"'


def test_sql_cargar_columnas_y_limite():
    sql = sql_cargar("llamadas", columnas=["cliente_id", "inicio"], limite=10)
    assert sql == 'select "cliente_id", "inicio" from evolve_anon."llamadas" limit 10'


def test_tabla_desconocida():
    with pytest.raises(ValueError):
        sql_cargar("usuarios")


def test_columna_no_valida():
    with pytest.raises(ValueError):
        sql_cargar("leads", columnas=["fecha; drop table leads"])


def test_todas_las_tablas_validas():
    for tabla in TABLAS:
        assert tabla in sql_cargar(tabla)


def test_falta_url(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # sin .env
    monkeypatch.delenv("EVOLVE_DB_URL", raising=False)
    with pytest.raises(RuntimeError):
        leer_url()
