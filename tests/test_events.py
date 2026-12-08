"""Testes automatizados para a API de eventos com persistência em SQLite."""

from collections.abc import Iterator
from contextlib import closing
from datetime import datetime
from pathlib import Path
import sqlite3

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app import database
from app.main import app


@pytest.fixture
def test_db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Configura um arquivo SQLite temporário e isolado para cada teste."""
    db_path = tmp_path / "test_app.db"
    monkeypatch.setattr(database, "DB_PATH", db_path)
    return db_path


@pytest.fixture
def client(test_db_path: Path) -> Iterator[TestClient]:
    """Fornece um cliente HTTP acionando o lifespan da aplicação no banco temporário."""
    with TestClient(app) as test_client:
        yield test_client


def test_list_events_returns_seeded_events_ordered_by_id(client: TestClient) -> None:
    """Deve listar os dois eventos iniciais do seed em ordem crescente de id."""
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


def test_seed_data_is_idempotent(test_db_path: Path, client: TestClient) -> None:
    """Reexecutar seed_data ou reiniciar o lifespan não deve duplicar eventos iniciais."""
    database.seed_data()

    with TestClient(app) as reopened_client:
        response = reopened_client.get("/api/events")

    assert response.status_code == status.HTTP_200_OK
    events = response.json()
    assert len(events) == 2
    assert [event["id"] for event in events] == [1, 2]
    assert test_db_path.exists()


def test_create_event_strips_whitespace_and_persists_in_sqlite(
    test_db_path: Path, client: TestClient
) -> None:
    """Deve cadastrar evento com strip de espaços e persistir no SQLite entre sessões."""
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

    # Reabre a aplicação sobre o mesmo banco para confirmar persistência real em disco
    with TestClient(app) as new_client:
        persisted_response = new_client.get("/api/events")

    assert persisted_response.status_code == status.HTTP_200_OK
    persisted_events = persisted_response.json()
    assert len(persisted_events) == 3
    assert persisted_events[-1] == created_event
    assert test_db_path.exists()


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
    """Deve rejeitar payloads inválidos com HTTP 422 sem alterar a tabela events."""
    response = client.post("/api/events", json=invalid_payload)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    list_response = client.get("/api/events")
    assert list_response.status_code == status.HTTP_200_OK
    assert len(list_response.json()) == 2


def test_database_tables_foreign_keys_and_cascade(client: TestClient) -> None:
    """Deve criar events/registrations, ativar foreign_keys e aplicar ON DELETE CASCADE."""
    with closing(database.get_connection()) as conn:
        fk_enabled = conn.execute("PRAGMA foreign_keys").fetchone()
        assert fk_enabled is not None and int(fk_enabled[0]) == 1

        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        assert {"events", "registrations"}.issubset(tables)

        indexes = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index'"
            ).fetchall()
        }
        assert "idx_registrations_event_id" in indexes

        with conn:
            conn.execute(
                """
                INSERT INTO registrations (
                    event_id, participant_name, participant_email, created_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (1, "João Silva", "joao@semana.edu.br", "2026-05-11T14:00:00+00:00"),
            )

        with pytest.raises(sqlite3.IntegrityError):
            with conn:
                conn.execute(
                    """
                    INSERT INTO registrations (
                        event_id, participant_name, participant_email, created_at
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        1,
                        "João Duplicado",
                        "joao@semana.edu.br",
                        "2026-05-11T14:05:00+00:00",
                    ),
                )

        with pytest.raises(sqlite3.IntegrityError):
            with conn:
                conn.execute(
                    """
                    INSERT INTO events (title, speaker, capacity, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    ("Inválido", "Palestrante", 0, "2026-05-11T14:00:00+00:00"),
                )

        with conn:
            conn.execute("DELETE FROM events WHERE id = ?", (1,))

        remaining = conn.execute(
            "SELECT COUNT(*) AS total FROM registrations WHERE event_id = ?",
            (1,),
        ).fetchone()
        assert remaining is not None and int(remaining["total"]) == 0


def test_docs_endpoint_responds_ok(client: TestClient) -> None:
    """Deve disponibilizar a documentação interativa Swagger UI em /docs."""
    docs_response = client.get("/docs")
    openapi_response = client.get("/openapi.json")

    assert docs_response.status_code == status.HTTP_200_OK
    assert openapi_response.status_code == status.HTTP_200_OK


def test_root_serves_frontend_index_html(client: TestClient) -> None:
    """Deve servir static/index.html em GET / com content-type text/html e conteúdo esperado."""
    response = client.get("/")

    assert response.status_code == status.HTTP_200_OK
    content_type = response.headers.get("content-type", "")
    assert "text/html" in content_type.lower()

    html = response.text
    assert "Gerenciador de Eventos da Semana Acadêmica" in html
    assert "/api/events" in html
    assert 'id="event-form"' in html
    assert "innerHTML" not in html


def test_static_mount_does_not_shadow_api_events_routes(client: TestClient) -> None:
    """O mount de arquivos estáticos em / não deve sombrear GET nem POST em /api/events."""
    root_response = client.get("/")
    assert root_response.status_code == status.HTTP_200_OK
    assert "text/html" in root_response.headers.get("content-type", "").lower()

    get_api_response = client.get("/api/events")
    assert get_api_response.status_code == status.HTTP_200_OK
    assert "application/json" in get_api_response.headers.get("content-type", "").lower()
    assert len(get_api_response.json()) == 2

    post_api_response = client.post(
        "/api/events",
        json={
            "title": "Palestra de Encerramento",
            "speaker": "Profa. Marina Duarte",
            "capacity": 80,
        },
    )
    assert post_api_response.status_code == status.HTTP_201_CREATED
    assert "application/json" in post_api_response.headers.get("content-type", "").lower()
    assert post_api_response.json()["id"] == 3


def test_dados_exemplo_sql_is_idempotent(tmp_path: Path) -> None:
    """Executar dados_exemplo.sql duas vezes deve manter 3 eventos com vagas esperadas."""
    sql_path = Path(__file__).resolve().parent.parent / "dados_exemplo.sql"
    sql_script = sql_path.read_text(encoding="utf-8")
    sample_db = tmp_path / "sample.db"

    with closing(sqlite3.connect(sample_db)) as conn:
        conn.row_factory = sqlite3.Row
        conn.executescript(sql_script)
        conn.executescript(sql_script)

        rows = conn.execute(
            """
            SELECT e.title, e.capacity, COUNT(r.id) AS total_registrations
            FROM events AS e
            LEFT JOIN registrations AS r ON r.event_id = e.id
            GROUP BY e.id
            ORDER BY e.capacity ASC
            """
        ).fetchall()

        assert len(rows) == 3
        summary = [
            (int(row["capacity"]), int(row["total_registrations"])) for row in rows
        ]
        assert summary == [(1, 1), (4, 2), (8, 0)]


def test_dados_exemplo_sql_works_after_seed_data(client: TestClient) -> None:
    """Executar dados_exemplo.sql após seed_data deve coexistir sem duplicações."""
    sql_path = Path(__file__).resolve().parent.parent / "dados_exemplo.sql"
    sql_script = sql_path.read_text(encoding="utf-8")

    with closing(database.get_connection()) as conn:
        conn.executescript(sql_script)
        conn.executescript(sql_script)

        total_events = conn.execute("SELECT COUNT(*) AS total FROM events").fetchone()
        total_registrations = conn.execute(
            "SELECT COUNT(*) AS total FROM registrations"
        ).fetchone()

    assert total_events is not None and int(total_events["total"]) == 5
    assert total_registrations is not None and int(total_registrations["total"]) == 3

