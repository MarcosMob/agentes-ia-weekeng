"""Servidor MCP SQLite somente leitura para inspeção do banco app.db."""

from contextlib import closing
import os
from pathlib import Path
import re
import sqlite3
import time

from mcp.server.fastmcp import FastMCP

_DEFAULT_DB_PATH: Path = Path(__file__).resolve().parent.parent / "app.db"
DB_PATH: Path = Path(os.getenv("DATABASE_PATH", str(_DEFAULT_DB_PATH)))
MAX_ROWS: int = 200
MAX_QUERY_SECONDS: float = 2.0
_PROGRESS_HANDLER_STEPS: int = 1000

mcp = FastMCP("sqlite-readonly")


def _get_readonly_connection() -> sqlite3.Connection:
    """Abre uma conexão SQLite estritamente somente leitura via URI mode=ro."""
    db_path = Path(DB_PATH)
    if not db_path.is_file():
        raise FileNotFoundError(
            f"Banco de dados SQLite não encontrado em: {db_path}"
        )

    uri = f"{db_path.resolve().as_uri()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON;")
    return conn


def _validate_readonly_query(query: str) -> str:
    """Valida que a consulta é uma única instrução SELECT sem comentários ou escrita."""
    if not isinstance(query, str):
        raise ValueError("A consulta SQL deve ser uma string.")

    cleaned = query.strip()
    if not cleaned:
        raise ValueError("A consulta SQL não pode ser vazia.")

    if "--" in cleaned or "/*" in cleaned or "*/" in cleaned:
        raise ValueError(
            "Comentários SQL não são permitidos em consultas somente leitura."
        )

    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].rstrip()

    if not cleaned:
        raise ValueError("A consulta SQL não pode ser vazia.")

    if ";" in cleaned:
        raise ValueError(
            "Apenas uma única instrução SELECT é permitida por consulta."
        )

    if not re.match(r"^SELECT\b", cleaned, flags=re.IGNORECASE):
        raise ValueError(
            "Apenas consultas iniciadas por SELECT são permitidas."
        )

    return cleaned


@mcp.tool()
def list_tables() -> list[str]:
    """Lista em ordem alfabética as tabelas de usuário do banco SQLite."""
    with closing(_get_readonly_connection()) as conn:
        rows = conn.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
            ORDER BY name ASC
            """
        ).fetchall()
    return [str(row["name"]) for row in rows]


@mcp.tool()
def describe_table(table_name: str) -> list[dict[str, object]]:
    """Retorna as colunas e metadados de uma tabela existente usando pragma_table_info."""
    if not isinstance(table_name, str) or not table_name.strip():
        raise ValueError("O nome da tabela é obrigatório.")

    normalized_name = table_name.strip()
    allowed_tables = list_tables()
    if normalized_name not in allowed_tables:
        raise ValueError(
            f"Tabela não encontrada ou não permitida: '{normalized_name}'."
        )

    with closing(_get_readonly_connection()) as conn:
        rows = conn.execute(
            """
            SELECT cid, name, type, "notnull", dflt_value, pk
            FROM pragma_table_info(?)
            ORDER BY cid ASC
            """,
            (normalized_name,),
        ).fetchall()

    return [
        {
            "cid": int(row["cid"]),
            "name": str(row["name"]),
            "type": str(row["type"]),
            "notnull": bool(row["notnull"]),
            "dflt_value": row["dflt_value"],
            "pk": int(row["pk"]),
        }
        for row in rows
    ]


@mcp.tool()
def run_readonly_query(query: str) -> dict[str, object]:
    """Executa uma única consulta SELECT somente leitura com limite de linhas e tempo."""
    validated_query = _validate_readonly_query(query)
    max_rows = MAX_ROWS
    max_seconds = MAX_QUERY_SECONDS
    deadline = time.monotonic() + max_seconds
    timed_out = False

    def _check_timeout() -> int:
        nonlocal timed_out
        if time.monotonic() > deadline:
            timed_out = True
            return 1
        return 0

    with closing(_get_readonly_connection()) as conn:
        conn.set_progress_handler(_check_timeout, _PROGRESS_HANDLER_STEPS)
        try:
            cursor = conn.execute(validated_query)
            fetched = cursor.fetchmany(max_rows + 1)
        except sqlite3.OperationalError as exc:
            if timed_out or "interrupted" in str(exc).lower():
                raise TimeoutError(
                    f"A consulta excedeu o tempo limite de {max_seconds:.1f}s."
                ) from exc
            raise ValueError(
                "Não foi possível executar a consulta somente leitura."
            ) from exc
        except sqlite3.DatabaseError as exc:
            raise ValueError(
                "Não foi possível executar a consulta somente leitura."
            ) from exc
        finally:
            conn.set_progress_handler(None, 0)

    truncated = len(fetched) > max_rows
    limited_rows = fetched[:max_rows]
    return {
        "rows": [dict(row) for row in limited_rows],
        "row_count": len(limited_rows),
        "truncated": truncated,
        "max_rows": max_rows,
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
