# Especificação do Starter — Gerenciador de Eventos da Semana Acadêmica

Este documento descreve o objetivo, os requisitos entregues, os critérios de aceite e os próximos desafios planejados para o repositório starter do **Gerenciador de Eventos da Semana Acadêmica**.

---

## 1. Objetivo

Fornecer uma aplicação base funcional, testada e governada por agentes de IA para gerenciar eventos da **Semana Acadêmica**, permitindo:

- Listar e cadastrar eventos por meio de uma API REST em **FastAPI** com persistência em **SQLite** (`app.db`).
- Visualizar e cadastrar eventos por uma interface web responsiva em **HTML, CSS e JavaScript puros**.
- Inspecionar o schema e os dados do banco de forma segura por meio de um **servidor MCP SQLite somente leitura**.
- Servir de fundação pronta e padronizada para a implementação incremental dos fluxos de **inscrições** e **cancelamentos** nas próximas etapas do workshop.

---

## 2. Requisitos Entregues no Starter

### 2.1. API REST de Eventos (`app/main.py` e `app/schemas.py`)
- **`GET /api/events`**: retorna todos os eventos cadastrados em ordem crescente de `id` (`200 OK`), serializados com `EventResponse` (`id`, `title`, `speaker`, `capacity`, `created_at`).
- **`POST /api/events`**: cadastra um novo evento (`201 Created`) validado com **Pydantic v2** (`EventCreate`):
  - `title`: `str` obrigatória, 1 a 150 caracteres (com `str_strip_whitespace=True`).
  - `speaker`: `str` obrigatória, 1 a 120 caracteres (com `str_strip_whitespace=True`).
  - `capacity`: `StrictInt` inteiro entre `1` e `10000` (rejeitando booleanos, floats e strings numéricas).
  - `extra="forbid"`: rejeita campos extras não previstos no contrato com `422`.
- Conformidade com `.agents/rules/fastapi-rules.md`: tipagem Python 3.10+, Pydantic v2, SQL parametrizado (`?`), códigos via `fastapi.status`, docstrings e mensagens de erro em português.
- Documentação OpenAPI/Swagger disponível em `/docs` e `/openapi.json`.

### 2.2. Persistência em SQLite (`app/database.py` e `dados_exemplo.sql`)
- Banco local `app.db` (configurável via variável `DATABASE_PATH`) com `PRAGMA foreign_keys = ON`, `PRAGMA busy_timeout = 5000` e `PRAGMA journal_mode = WAL` em arquivos em disco.
- Tabelas criadas automaticamente no `lifespan` via `init_db()`:
  - `events (id, title, speaker, capacity, created_at)` com `CHECK (capacity > 0 AND capacity <= 10000)`.
  - `registrations (id, event_id, participant_name, participant_email, created_at)` com `FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE` e `UNIQUE (event_id, participant_email)`.
  - Índice `idx_registrations_event_id` em `registrations (event_id)`.
- Carga inicial idempotente via `seed_data()` (2 eventos iniciais caso a tabela esteja vazia).
- Script `dados_exemplo.sql` idempotente com 3 cenários de demonstração (capacidade 1 lotado, capacidade 4 com 2 vagas restantes e capacidade 8 sem inscrições).

### 2.3. Interface Web Estática (`static/index.html`)
- Arquivo autocontido em **HTML, CSS e JavaScript puros** (sem frameworks ou bundlers), responsivo e em português.
- Servido na rota raiz `/` via `StaticFiles(directory=STATIC_DIR, html=True)` montado **após** todas as rotas da API, garantindo que `/api/events` e `/docs` não sejam sombreados.
- Listagem via `GET /api/events` exibindo `id`, `title`, `speaker`, `capacity` e `created_at` formatada, com tratamento de carregamento, estado vazio e erros.
- Formulário de cadastro via `POST /api/events` enviando `capacity` como `Number(...)` inteiro em JSON, exibindo erros em português (incluindo `422`) e recarregando a lista após sucesso.
- **Proteção contra XSS:** toda renderização de dados vindos da API utiliza exclusivamente `textContent` e construção segura de nós DOM (`document.createElement`), sem uso de `innerHTML`.

### 2.4. Servidor MCP SQLite Somente Leitura (`mcp_server/sqlite_mcp.py`)
- Implementado com SDK `mcp>=1,<2` (`FastMCP("sqlite-readonly")`) em modo estritamente somente leitura (`?mode=ro` + `PRAGMA query_only = ON`).
- Ferramentas expostas:
  - `list_tables`: lista tabelas de usuário do banco.
  - `describe_table`: retorna colunas e metadados via `pragma_table_info`.
  - `run_readonly_query`: executa uma única instrução `SELECT` (sem comentários SQL ou múltiplas instruções), com limite de linhas (`MAX_ROWS = 200`) e timeout (`MAX_QUERY_SECONDS = 2.0`).

### 2.5. Governança de Agentes (`.agents/`)
- **Regras:** `.agents/rules/fastapi-rules.md` aplicada a `app/**/*.py`.
- **Skill:** `.agents/skills/criar-endpoint/SKILL.md` com o fluxo padrão para criação de endpoints.
- **Subagentes:** `.agents/agents/dev-backend.md` (`inheritMcp: true`) e `.agents/agents/qa-reviewer.md` (`inheritMcp: false`).
- **Configuração MCP:** `.agents/mcp_config.json` registrando o servidor `sqlite`.
- **Hook:** `.agents/hooks.json` e `.agents/scripts/auto_pytest.py` executando `pytest -q` automaticamente em `PostToolUse` para ferramentas de edição de arquivo.

### 2.6. Testes Automatizados (`tests/`)
- `tests/test_events.py`: cobre listagem, seed idempotente, cadastro com persistência, valores-limite, rejeição de payloads inválidos (`422`), integridade de tabelas/chaves estrangeiras/`ON DELETE CASCADE`, `dados_exemplo.sql`, `/docs` e entrega da interface web em `/` sem sombrear `/api/events`.
- `tests/test_sqlite_mcp.py`: cobre listagem de tabelas, descrição de colunas, consultas `SELECT` válidas, bloqueio de escrita/DDL/comentários/múltiplas instruções, truncamento de linhas e timeout.

---

## 3. Critérios de Aceite do Starter

- [x] `GET /api/events` retorna `200 OK` com os eventos cadastrados em ordem crescente de `id`.
- [x] `POST /api/events` valida o payload com Pydantic v2, persiste o evento em `app.db` e retorna `201 Created` (ou `422` para entradas inválidas).
- [x] `GET /` retorna `200 OK` com `Content-Type: text/html` servindo `static/index.html`.
- [x] `GET /docs` e `GET /openapi.json` respondem `200 OK` e não são sombreados pelo mount em `/`.
- [x] `static/index.html` lista eventos, cadastra novos eventos enviando `capacity` numérico inteiro e não utiliza `innerHTML` com dados da API.
- [x] O banco `app.db` contém as tabelas `events` e `registrations` com `FOREIGN KEY ... ON DELETE CASCADE` e `UNIQUE (event_id, participant_email)`.
- [x] `dados_exemplo.sql` é idempotente e gera os 3 cenários esperados (capacidade 1 lotado, capacidade 4 com 2 inscrições e capacidade 8 com 0 inscrições).
- [x] O servidor MCP `sqlite` opera exclusivamente em modo leitura e rejeita comandos de escrita.
- [x] `.gitignore` ignora `.env`, `__pycache__/`, `.venv/`, `*.pyc`, `.pytest_cache/`, `app.db` e arquivos auxiliares do SQLite (`*.db-wal`, `*.db-shm`, `*.db-journal`).
- [x] `pytest -v` executa com 100% dos testes aprovados e sem warnings.

---

## 4. Próximos Desafios Planejados (Fora do Escopo deste Starter)

Os itens abaixo **não fazem parte do starter atual** e serão desenvolvidos nas próximas etapas do workshop utilizando o fluxo de governança em `.agents/` (MCP `sqlite` + skill `criar-endpoint` + `dev-backend` + `qa-reviewer`):

1. **Inscrições em eventos (`registrations`):**
   - Criar endpoint para inscrever um participante em um evento (validando existência do evento, unicidade de e-mail por evento e disponibilidade de vagas sob controle transacional `BEGIN IMMEDIATE`).
   - Criar endpoint para listar inscrições de um evento e/ou enriquecer a consulta de eventos com vagas ocupadas e disponíveis.
2. **Cancelamento de inscrições:**
   - Criar endpoint para cancelar uma inscrição existente, liberando a vaga de forma consistente e retornando status HTTP adequado para inscrição inexistente.
3. **Evolução da interface web (`static/index.html`):**
   - Exibir vagas disponíveis/lotação por evento, adicionar formulário de inscrição e ação de cancelamento mantendo a proteção contra XSS.
4. **Cobertura de testes para os novos fluxos:**
   - Adicionar testes de sucesso, erros (`404`, `409`, `422`), concorrência/lotação e fluxo completo de inscrição seguida de cancelamento.
