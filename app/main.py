"""Aplicação FastAPI com persistência SQLite para a Semana Acadêmica."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from fastapi import FastAPI, HTTPException, status
from fastapi.staticfiles import StaticFiles

from app.database import get_connection, init_db, seed_data
from app.schemas import EventCreate, EventResponse

STATIC_DIR: Path = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Inicializa o banco SQLite e garante carga inicial antes de aceitar requisições."""
    init_db()
    seed_data()
    yield


app = FastAPI(
    title="Gerenciador de Eventos da Semana Acadêmica",
    description=(
        "API REST com persistência em SQLite para listagem e cadastro "
        "de eventos da Semana Acadêmica."
    ),
    version="0.2.0",
    lifespan=lifespan,
)


@app.get(
    "/api/events",
    response_model=list[EventResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar eventos",
)
def list_events() -> list[EventResponse]:
    """Retorna todos os eventos cadastrados em ordem crescente de identificador."""
    try:
        with closing(get_connection()) as conn:
            rows = conn.execute(
                """
                SELECT id, title, speaker, capacity, created_at
                FROM events
                ORDER BY id ASC
                """
            ).fetchall()
    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno ao consultar os eventos cadastrados.",
        ) from exc

    return [EventResponse.model_validate(dict(row)) for row in rows]


@app.post(
    "/api/events",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Criar evento",
)
def create_event(payload: EventCreate) -> EventResponse:
    """Cadastra um novo evento da Semana Acadêmica no banco SQLite."""
    created_at = datetime.now(timezone.utc).isoformat()
    try:
        with closing(get_connection()) as conn:
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO events (title, speaker, capacity, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (payload.title, payload.speaker, payload.capacity, created_at),
                )
                event_id = cursor.lastrowid
                row = conn.execute(
                    """
                    SELECT id, title, speaker, capacity, created_at
                    FROM events
                    WHERE id = ?
                    """,
                    (event_id,),
                ).fetchone()
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Os dados informados violam as restrições de integridade do evento.",
        ) from exc
    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno ao cadastrar o evento.",
        ) from exc

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Não foi possível recuperar o evento após o cadastro.",
        )

    return EventResponse.model_validate(dict(row))


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
