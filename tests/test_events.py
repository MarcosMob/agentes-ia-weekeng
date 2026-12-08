"""Testes automatizados para os endpoints de eventos em memória."""

from datetime import datetime

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.main import app, reset_events_store


@pytest.fixture(autouse=True)
def reset_store() -> None:
    """Garante estado inicial isolado em memória antes de cada teste."""
    reset_events_store()


@pytest.fixture
def client() -> TestClient:
    """Fornece um cliente HTTP de testes para a aplicação FastAPI."""
    return TestClient(app)


def test_list_events_returns_initial_events_ordered_by_id(client: TestClient) -> None:
    """Deve listar os dois eventos iniciais em ordem crescente de id com todos os campos."""
    response = client.get("/api/events")

    assert response.status_code == status.HTTP_200_OK
    events = response.json()
    assert isinstance(events, list)
    assert len(events) == 2

    ids = [event["id"] for event in events]
    assert ids == [1, 2]

    expected_fields = {"id", "title", "speaker", "capacity", "created_at"}
    for event in events:
        assert set(event.keys()) == expected_fields
        assert isinstance(event["id"], int)
        assert isinstance(event["title"], str) and len(event["title"]) >= 1
        assert isinstance(event["speaker"], str) and len(event["speaker"]) >= 1
        assert isinstance(event["capacity"], int) and 1 <= event["capacity"] <= 10000
        parsed_created_at = datetime.fromisoformat(event["created_at"])
        assert parsed_created_at.tzinfo is not None


def test_create_event_strips_whitespace_and_persists_in_memory(
    client: TestClient,
) -> None:
    """Deve criar evento com strip de espaços e retorná-lo no GET em ordem crescente."""
    payload = {
        "title": "   Minicurso de Testes Automatizados com Pytest   ",
        "speaker": "   Profa. Carla Nogueira   ",
        "capacity": 60,
    }

    create_response = client.post("/api/events", json=payload)

    assert create_response.status_code == status.HTTP_201_CREATED
    created_event = create_response.json()
    assert created_event["id"] == 3
    assert created_event["title"] == "Minicurso de Testes Automatizados com Pytest"
    assert created_event["speaker"] == "Profa. Carla Nogueira"
    assert created_event["capacity"] == 60
    assert datetime.fromisoformat(created_event["created_at"]).tzinfo is not None

    list_response = client.get("/api/events")
    assert list_response.status_code == status.HTTP_200_OK
    events = list_response.json()
    assert len(events) == 3
    assert [event["id"] for event in events] == [1, 2, 3]
    assert events[-1] == created_event


@pytest.mark.parametrize(
    "payload",
    [
        {"title": "A", "speaker": "B", "capacity": 1},
        {"title": "T" * 150, "speaker": "S" * 120, "capacity": 10000},
    ],
    ids=["limites_minimos", "limites_maximos"],
)
def test_create_event_accepts_boundary_values(
    client: TestClient, payload: dict[str, object]
) -> None:
    """Deve aceitar valores exatamente nos limites válidos do contrato."""
    response = client.post("/api/events", json=payload)

    assert response.status_code == status.HTTP_201_CREATED
    body = response.json()
    assert body["id"] == 3
    assert body["title"] == payload["title"]
    assert body["speaker"] == payload["speaker"]
    assert body["capacity"] == payload["capacity"]


@pytest.mark.parametrize(
    "invalid_payload",
    [
        {"title": "", "speaker": "Palestrante", "capacity": 20},
        {"title": "   ", "speaker": "Palestrante", "capacity": 20},
        {"title": "Evento", "speaker": "", "capacity": 20},
        {"title": "Evento", "speaker": "   ", "capacity": 20},
        {"title": "A" * 151, "speaker": "Palestrante", "capacity": 20},
        {"title": "Evento", "speaker": "B" * 121, "capacity": 20},
        {"title": "Evento", "speaker": "Palestrante", "capacity": 0},
        {"title": "Evento", "speaker": "Palestrante", "capacity": -5},
        {"title": "Evento", "speaker": "Palestrante", "capacity": 10001},
        {"title": "Evento", "speaker": "Palestrante", "capacity": True},
        {"title": "Evento", "speaker": "Palestrante", "capacity": 10.5},
        {"title": "Evento", "speaker": "Palestrante", "capacity": "50"},
        {"speaker": "Palestrante", "capacity": 20},
        {"title": "Evento", "capacity": 20},
        {"title": "Evento", "speaker": "Palestrante"},
        {},
        {
            "title": "Evento",
            "speaker": "Palestrante",
            "capacity": 20,
            "extra_field": "nao_permitido",
        },
    ],
    ids=[
        "titulo_vazio",
        "titulo_apenas_espacos",
        "palestrante_vazio",
        "palestrante_apenas_espacos",
        "titulo_acima_150",
        "palestrante_acima_120",
        "capacidade_zero",
        "capacidade_negativa",
        "capacidade_acima_10000",
        "capacidade_booleana",
        "capacidade_float",
        "capacidade_string",
        "sem_titulo",
        "sem_palestrante",
        "sem_capacidade",
        "payload_vazio",
        "campo_extra_nao_permitido",
    ],
)
def test_create_event_rejects_invalid_payloads(
    client: TestClient, invalid_payload: dict[str, object]
) -> None:
    """Deve rejeitar payloads inválidos com HTTP 422 sem alterar os eventos existentes."""
    response = client.post("/api/events", json=invalid_payload)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    list_response = client.get("/api/events")
    assert list_response.status_code == status.HTTP_200_OK
    assert len(list_response.json()) == 2


def test_docs_endpoint_responds_ok(client: TestClient) -> None:
    """Deve disponibilizar a documentação interativa Swagger UI em /docs."""
    docs_response = client.get("/docs")
    openapi_response = client.get("/openapi.json")

    assert docs_response.status_code == status.HTTP_200_OK
    assert openapi_response.status_code == status.HTTP_200_OK
