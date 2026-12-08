"""Testes automatizados do servidor MCP SQLite somente leitura."""

from contextlib import closing
from pathlib import Path
import sqlite3

import pytest

from app import database
from mcp_server import sqlite_mcp


@pytest.fixture
def mcp_test_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Inicializa um banco SQLite temporário isolado para os testes do MCP."""
    db_path = tmp_path / "test_mcp.db"
    monkeypatch.setattr(database, "DB_PATH", db_path)
    monkeypatch.setattr(sqlite_mcp, "DB_PATH", db_path)
    database.init_db()
    database.seed_data()
    return db_path


def test_fastmcp_registers_three_readonly_tools() -> None:
    """Deve registrar exatamente as 3 tools somente leitura em FastMCP('sqlite-readonly')."""
    assert sqlite_mcp.mcp.name == "sqlite-readonly"
    registered_names = {
        tool.name for tool in sqlite_mcp.mcp._tool_manager.list_tools()
    }
    assert registered_names == {
        "list_tables",
        "describe_table",
        "run_readonly_query",
    }


def test_list_tables_ignores_sqlite_internal_tables(mcp_test_db: Path) -> None:
    """Deve listar events e registrations em ordem alfabética, ignorando sqlite_*."""
    tables = sqlite_mcp.list_tables()

    assert tables == ["events", "registrations"]
    assert all(not name.startswith("sqlite_") for name in tables)


def test_describe_table_returns_real_columns(mcp_test_db: Path) -> None:
    """Deve retornar metadados reais das colunas de events e registrations."""
    events_columns = sqlite_mcp.describe_table("events")
    event_col_names = [column["name"] for column in events_columns]
    assert event_col_names == ["id", "title", "speaker", "capacity", "created_at"]
    assert events_columns[0]["pk"] == 1
    assert events_columns[1]["notnull"] is True

    registrations_columns = sqlite_mcp.describe_table("registrations")
    reg_col_names = [column["name"] for column in registrations_columns]
    assert reg_col_names == [
        "id",
        "event_id",
        "participant_name",
        "participant_email",
        "created_at",
    ]


@pytest.mark.parametrize(
    "invalid_table_name",
    [
        "",
        "   ",
        "tabela_inexistente",
        "sqlite_master",
        "sqlite_sequence",
        "events; DROP TABLE events; --",
        "events' OR '1'='1",
    ],
    ids=[
        "vazio",
        "espacos",
        "inexistente",
        "sqlite_master",
        "sqlite_sequence",
        "injection_drop",
        "injection_or",
    ],
)
def test_describe_table_rejects_invalid_and_internal_tables(
    mcp_test_db: Path, invalid_table_name: str
) -> None:
    """Deve rejeitar tabelas inexistentes, internas sqlite_* e nomes maliciosos."""
    with pytest.raises(ValueError):
        sqlite_mcp.describe_table(invalid_table_name)


@pytest.mark.parametrize(
    "query",
    [
        "SELECT id, title, capacity FROM events ORDER BY id ASC",
        "  select id, title, capacity from events order by id asc;  ",
    ],
    ids=["sem_ponto_e_virgula", "com_ponto_e_virgula_final"],
)
def test_run_readonly_query_executes_valid_select(
    mcp_test_db: Path, query: str
) -> None:
    """Deve executar SELECT único (com ou sem ';' final) e retornar linhas válidas."""
    result = sqlite_mcp.run_readonly_query(query)

    assert result["row_count"] == 2
    assert result["truncated"] is False
    assert result["max_rows"] == sqlite_mcp.MAX_ROWS
    rows = result["rows"]
    assert isinstance(rows, list)
    assert len(rows) == 2
    assert [row["id"] for row in rows] == [1, 2]


@pytest.mark.parametrize(
    "blocked_query",
    [
        "",
        "   ",
        ";",
        "INSERT INTO events (title, speaker, capacity, created_at) VALUES ('X', 'Y', 10, '2026-01-01')",
        "UPDATE events SET capacity = 999 WHERE id = 1",
        "DELETE FROM events WHERE id = 1",
        "DROP TABLE events",
        "CREATE TABLE hack (id INTEGER)",
        "ALTER TABLE events ADD COLUMN hacked TEXT",
        "REPLACE INTO events (id, title, speaker, capacity, created_at) VALUES (1, 'X', 'Y', 10, '2026-01-01')",
        "PRAGMA query_only = OFF",
        "ATTACH DATABASE ':memory:' AS extra",
        "DETACH DATABASE main",
        "VACUUM",
        "REINDEX",
        "BEGIN IMMEDIATE",
        "COMMIT",
        "ROLLBACK",
        "WITH cte AS (SELECT * FROM events) SELECT * FROM cte",
        "SELECT 1; DELETE FROM events",
        "SELECT * FROM events;;",
        "SELECT * FROM events -- comentario",
        "SELECT /* comentario */ * FROM events",
    ],
    ids=[
        "vazio",
        "espacos",
        "somente_ponto_virgula",
        "insert",
        "update",
        "delete",
        "drop",
        "create",
        "alter",
        "replace",
        "pragma",
        "attach",
        "detach",
        "vacuum",
        "reindex",
        "begin",
        "commit",
        "rollback",
        "with_cte",
        "multi_statement",
        "duplo_ponto_virgula",
        "comentario_linha",
        "comentario_bloco",
    ],
)
def test_run_readonly_query_rejects_write_and_abusive_queries(
    mcp_test_db: Path, blocked_query: str
) -> None:
    """Deve rejeitar comandos de escrita, DDL, múltiplos statements e comentários SQL."""
    with pytest.raises(ValueError):
        sqlite_mcp.run_readonly_query(blocked_query)

    # Confirma que o banco não sofreu nenhuma alteração
    check = sqlite_mcp.run_readonly_query("SELECT COUNT(*) AS total FROM events")
    assert check["rows"] == [{"total": 2}]


def test_readonly_connection_enforces_sqlite_mode_ro(mcp_test_db: Path) -> None:
    """A conexão SQLite aberta via URI mode=ro + query_only deve bloquear escrita no engine."""
    with closing(sqlite_mcp._get_readonly_connection()) as conn:
        with pytest.raises(sqlite3.OperationalError):
            conn.execute("DELETE FROM events WHERE id = 1")


def test_missing_database_file_raises_file_not_found(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Deve levantar FileNotFoundError claro sem criar banco novo quando o arquivo não existe."""
    missing_db = tmp_path / "inexistente.db"
    monkeypatch.setattr(sqlite_mcp, "DB_PATH", missing_db)

    with pytest.raises(FileNotFoundError):
        sqlite_mcp.list_tables()

    assert not missing_db.exists()


def test_run_readonly_query_truncates_above_max_rows(
    mcp_test_db: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Deve truncar resultados acima de MAX_ROWS e sinalizar truncated=True."""
    with closing(database.get_connection()) as conn:
        with conn:
            conn.executemany(
                """
                INSERT INTO events (title, speaker, capacity, created_at)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (f"Evento Extra {idx}", "Palestrante", 20, "2026-05-12T10:00:00+00:00")
                    for idx in range(5)
                ],
            )

    monkeypatch.setattr(sqlite_mcp, "MAX_ROWS", 3)
    result = sqlite_mcp.run_readonly_query("SELECT id, title FROM events ORDER BY id ASC")

    assert result["row_count"] == 3
    assert len(result["rows"]) == 3
    assert result["truncated"] is True
    assert result["max_rows"] == 3


def test_run_readonly_query_enforces_timeout(
    mcp_test_db: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Deve interromper consultas lentas via set_progress_handler e lançar TimeoutError."""
    monkeypatch.setattr(sqlite_mcp, "MAX_QUERY_SECONDS", 0.001)
    monkeypatch.setattr(sqlite_mcp, "_PROGRESS_HANDLER_STEPS", 10)

    # Cross join puro em SELECT (~2^20 combinações) para acionar o progress handler
    pair = "(SELECT 1 AS n UNION ALL SELECT 2 AS n)"
    joins = ", ".join(f"{pair} AS t{i}" for i in range(20))
    heavy_select = f"SELECT COUNT(*) AS total FROM {joins}"

    with pytest.raises(TimeoutError):
        sqlite_mcp.run_readonly_query(heavy_select)
