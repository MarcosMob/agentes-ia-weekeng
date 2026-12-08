"""Gerenciamento de conexão, schema e carga inicial do banco SQLite."""

from collections.abc import Iterator
from contextlib import closing, contextmanager
import os
from pathlib import Path
import sqlite3

DB_PATH: Path = Path(os.getenv("DATABASE_PATH", "app.db"))

_INITIAL_EVENTS: tuple[tuple[str, str, int, str], ...] = (
    (
        "Abertura da Semana Acadêmica: Tendências em Engenharia de Software",
        "Profa. Dra. Helena Martins",
        120,
        "2026-05-11T13:00:00+00:00",
    ),
    (
        "Workshop Prático de APIs Modernas com FastAPI",
        "Prof. Me. Lucas Oliveira",
        40,
        "2026-05-11T15:00:00+00:00",
    ),
)


def get_connection() -> sqlite3.Connection:
    """Abre e configura uma conexão SQLite com o caminho atual de DB_PATH."""
    db_path = Path(DB_PATH)
    if str(db_path) != ":memory:":
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


@contextmanager
def immediate_transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Executa um bloco em transação explícita BEGIN IMMEDIATE com rollback seguro."""
    previous_level = conn.isolation_level
    conn.isolation_level = None
    try:
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
            conn.execute("COMMIT")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
    finally:
        conn.isolation_level = previous_level


def init_db() -> None:
    """Inicializa as tabelas e índices necessários no banco SQLite."""
    with closing(get_connection()) as conn:
        if str(Path(DB_PATH)) != ":memory:":
            conn.execute("PRAGMA journal_mode = WAL;")
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    speaker TEXT NOT NULL,
                    capacity INTEGER NOT NULL CHECK (capacity > 0 AND capacity <= 10000),
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS registrations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id INTEGER NOT NULL,
                    participant_name TEXT NOT NULL,
                    participant_email TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
                    UNIQUE (event_id, participant_email)
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_registrations_event_id
                ON registrations (event_id)
                """
            )


def seed_data() -> None:
    """Insere dois eventos iniciais da Semana Acadêmica caso a tabela esteja vazia."""
    with closing(get_connection()) as conn:
        with immediate_transaction(conn):
            row = conn.execute("SELECT COUNT(*) AS total FROM events").fetchone()
            if row is not None and int(row["total"]) == 0:
                conn.executemany(
                    """
                    INSERT INTO events (title, speaker, capacity, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    _INITIAL_EVENTS,
                )
