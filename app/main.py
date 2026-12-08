"""Aplicação FastAPI em memória para o Gerenciador de Eventos da Semana Acadêmica."""

from datetime import datetime, timezone
from threading import Lock

from fastapi import FastAPI, status

from app.schemas import EventCreate, EventResponse

app = FastAPI(
    title="Gerenciador de Eventos da Semana Acadêmica",
    description=(
        "API REST em memória para listagem e cadastro de eventos "
        "da Semana Acadêmica."
    ),
    version="0.1.0",
)

_store_lock = Lock()
_events_store: list[EventResponse] = []
_next_event_id: int = 1


def _build_initial_events() -> list[EventResponse]:
    """Constrói os eventos fictícios iniciais temáticos da Semana Acadêmica."""
    return [
        EventResponse(
            id=1,
            title="Abertura da Semana Acadêmica: Tendências em Engenharia de Software",
            speaker="Profa. Dra. Helena Martins",
            capacity=120,
            created_at=datetime(2026, 5, 11, 13, 0, 0, tzinfo=timezone.utc),
        ),
        EventResponse(
            id=2,
            title="Workshop Prático de APIs Modernas com FastAPI",
            speaker="Prof. Me. Lucas Oliveira",
            capacity=40,
            created_at=datetime(2026, 5, 11, 15, 0, 0, tzinfo=timezone.utc),
        ),
    ]


def reset_events_store() -> None:
    """Restaura o armazenamento em memória para o estado inicial com dois eventos."""
    global _next_event_id
    with _store_lock:
        _events_store.clear()
        _events_store.extend(_build_initial_events())
        _next_event_id = max((event.id for event in _events_store), default=0) + 1


reset_events_store()


@app.get(
    "/api/events",
    response_model=list[EventResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar eventos",
)
def list_events() -> list[EventResponse]:
    """Retorna todos os eventos cadastrados em ordem crescente de identificador."""
    with _store_lock:
        ordered_events = sorted(_events_store, key=lambda event: event.id)
        return [event.model_copy() for event in ordered_events]


@app.post(
    "/api/events",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Criar evento",
)
def create_event(payload: EventCreate) -> EventResponse:
    """Cadastra um novo evento da Semana Acadêmica em memória."""
    global _next_event_id
    with _store_lock:
        event_data = payload.model_dump()
        event_data["id"] = _next_event_id
        event_data["created_at"] = datetime.now(timezone.utc)
        new_event = EventResponse.model_validate(event_data)
        _events_store.append(new_event)
        _next_event_id += 1
        return new_event.model_copy()
