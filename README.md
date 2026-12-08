# Gerenciador de Eventos da Semana Acadêmica (`agentes-ia-weekeng`)

Aplicação **starter** para gerenciamento de eventos da **Semana Acadêmica**, construída com **Python 3.10+**, **FastAPI**, **SQLite local (`app.db`)**, **HTML/CSS/JavaScript puros**, **servidor MCP SQLite somente leitura** e **suíte de testes automatizados (`pytest` + `httpx`)**.

Este repositório serve como ponto de partida estruturado para o workshop, trazendo o backend de eventos, interface web responsiva, governança de agentes em `.agents/` e base de dados pronta para os próximos desafios (inscrições e cancelamentos).

---

## Pré-requisitos

- **Python 3.10 ou superior**
- `pip` e módulo `venv` instalados
- *(Opcional)* CLI `sqlite3` para carregar scripts SQL diretamente pelo terminal (também é possível carregar via Python padrão, conforme abaixo)

---

## Setup do Ambiente (Linux e Windows)

### 1. Clonar o repositório e acessar a pasta do projeto

```bash
git clone <url-do-repositorio>
cd weekeng-workshop
```

### 2. Criar e ativar o ambiente virtual (`.venv`)

**Linux / macOS (bash/zsh):**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Windows (Prompt de Comando — CMD):**

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

### 3. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 4. Inicializar o banco SQLite local (`app.db`)

O banco `app.db` é criado e populado automaticamente na inicialização da aplicação FastAPI (`lifespan`), mas também pode ser inicializado manualmente:

**Linux / macOS:**

```bash
python3 -c "from app.database import init_db, seed_data; init_db(); seed_data()"
```

**Windows (PowerShell / CMD):**

```powershell
python -c "from app.database import init_db, seed_data; init_db(); seed_data()"
```

### 5. Nota sobre Python no MCP e no Hook (Windows vs Linux)

Os arquivos de configuração em `.agents/` usam `python3` por padrão (padrão em Linux/macOS):

- **`.agents/mcp_config.json`**: configura o servidor MCP `sqlite` (`"command": "python3"`, `"args": ["mcp_server/sqlite_mcp.py"]`).
- **`.agents/hooks.json`**: configura o hook `auto-pytest` (`"command": "python3 scripts/auto_pytest.py"`).

**No Windows**, caso o comando `python3` não esteja disponível no `PATH` (ou aponte para o alias da Microsoft Store), ajuste o comando para `python` ou para o caminho do interpretador da `.venv` (por exemplo `.venv\\Scripts\\python.exe`). Além disso, garanta que o interpretador acionado pelo servidor MCP tenha o pacote `mcp` instalado (`pip install -r requirements.txt` na `.venv`).

---

## Execução e Testes

### Subir a aplicação em modo desenvolvimento

Com a `.venv` ativada:

```bash
uvicorn app.main:app --reload
```

Com o servidor ativo, acesse:

- **Interface Web:** `http://127.0.0.1:8000/`
- **Documentação Interativa da API (Swagger UI):** `http://127.0.0.1:8000/docs`
- **Endpoint de Eventos (JSON):** `http://127.0.0.1:8000/api/events`

### Executar a suíte de testes automatizados

**Linux / macOS:**

```bash
pytest -v
```

*(ou diretamente sem ativar a `.venv`: `.venv/bin/python -m pytest -v`)*

**Windows (PowerShell / CMD):**

```powershell
pytest -v
```

*(ou diretamente sem ativar a `.venv`: `.\.venv\Scripts\python.exe -m pytest -v`)*

---

## Arquitetura do Starter

```text
.
├── app/
│   ├── __init__.py          # Pacote da aplicação backend
│   ├── database.py          # Conexão SQLite, schema (events/registrations), transações e seed inicial
│   ├── schemas.py           # Modelos Pydantic v2 (EventCreate, EventResponse)
│   └── main.py              # Rotas GET/POST /api/events e mount de StaticFiles em /
├── static/
│   └── index.html           # Interface web responsiva (HTML/CSS/JS puros, proteção contra XSS)
├── mcp_server/
│   ├── __init__.py          # Pacote do servidor MCP
│   └── sqlite_mcp.py        # Servidor MCP SQLite somente leitura (list_tables, describe_table, run_readonly_query)
├── tests/
│   ├── __init__.py          # Pacote de testes
│   ├── test_events.py       # Testes da API de eventos, banco SQLite, dados de exemplo e frontend em /
│   └── test_sqlite_mcp.py   # Testes do servidor MCP somente leitura e proteções de segurança
├── .agents/
│   ├── rules/
│   │   └── fastapi-rules.md # Regras obrigatórias de tipagem, Pydantic v2, SQL parametrizado e PT-BR
│   ├── skills/
│   │   └── criar-endpoint/
│   │       └── SKILL.md     # Playbook padronizado para criação de novos endpoints
│   ├── agents/
│   │   ├── dev-backend.md   # Subagente de desenvolvimento backend (inheritMcp: true)
│   │   └── qa-reviewer.md   # Subagente de revisão de QA somente leitura (inheritMcp: false)
│   ├── scripts/
│   │   └── auto_pytest.py   # Script executado pelo hook PostToolUse
│   ├── mcp_config.json      # Registro do servidor MCP sqlite
│   └── hooks.json           # Configuração do hook auto-pytest
├── dados_exemplo.sql        # Script SQL idempotente com cenários de demonstração
├── requirements.txt         # Dependências Python do projeto
├── task.md                  # Especificação estruturada do starter, critérios de aceite e próximos desafios
├── AGENTS.md                # Contexto e diretrizes de governança para agentes de IA
└── README.md                # Este guia
```

### Destaques da Governança em `.agents/`

- **Rules (`.agents/rules/fastapi-rules.md`):** exige tipagem Python 3.10+, Pydantic v2, SQL parametrizado, constantes `fastapi.status`, docstrings e mensagens de erro em português para todo arquivo em `app/**/*.py`.
- **Skill (`.agents/skills/criar-endpoint/SKILL.md`):** define o fluxo padrão para criar endpoints (inspecionar schema via MCP `sqlite`, criar schemas em `app/schemas.py`, implementar rota em `app/main.py`, escrever testes e rodar `pytest -v`).
- **Subagentes (`.agents/agents/`):** separação de responsabilidades com isolamento de privilégios (`dev-backend` com `inheritMcp: true` e `qa-reviewer` com `inheritMcp: false`).
- **MCP SQLite (`mcp_server/sqlite_mcp.py`):** expõe `list_tables`, `describe_table` e `run_readonly_query` em modo estritamente somente leitura (`mode=ro`, `PRAGMA query_only = ON`, limite de linhas e timeout).
- **Hook (`auto-pytest`):** executa `pytest -q` automaticamente após edições via ferramentas de arquivo (`PostToolUse`), mantendo a execução manual de `pytest -v` obrigatória para validação completa.

---

## Dados de Demonstração (`dados_exemplo.sql`)

O arquivo `dados_exemplo.sql` é **idempotente** (pode ser executado múltiplas vezes sem duplicar registros) e pode coexistir com os dois eventos inseridos por `seed_data()`.

### Cenários incluídos

1. **Capacidade 1 — Lotado (1/1 inscrição):**
   - *Mentoria Individual de Carreira em Engenharia de Software* (Profa. Dra. Beatriz Almeida) — 1 inscrição registrada (`ana.ferreira@semana.edu.br`).
2. **Capacidade 4 — Com vagas disponíveis (2/4 inscrições, restam 2 vagas):**
   - *Laboratório de Bancos de Dados com SQLite* (Prof. Me. Ricardo Santos) — 2 inscrições registradas (`bruno.lima@semana.edu.br`, `camila.mendes@semana.edu.br`).
3. **Capacidade 8 — Sem inscrições (0/8 inscrições):**
   - *Roda de Conversa: Inteligência Artificial na Graduação* (Dr. Eduardo Nogueira) — 0 inscrições registradas.

### Como carregar `dados_exemplo.sql` no `app.db`

**Linux / macOS (usando `sqlite3` CLI):**

```bash
sqlite3 app.db < dados_exemplo.sql
```

**Linux / macOS (usando Python, sem depender do binário `sqlite3`):**

```bash
python3 -c "import sqlite3, pathlib; conn = sqlite3.connect('app.db'); conn.executescript(pathlib.Path('dados_exemplo.sql').read_text(encoding='utf-8')); conn.close()"
```

**Windows (PowerShell — usando `sqlite3` CLI, se instalado):**

```powershell
Get-Content -Raw -Encoding UTF8 dados_exemplo.sql | sqlite3 app.db
```

**Windows (PowerShell / CMD — usando Python, recomendado por funcionar sem instalar o `sqlite3` CLI):**

```powershell
python -c "import sqlite3, pathlib; conn = sqlite3.connect('app.db'); conn.executescript(pathlib.Path('dados_exemplo.sql').read_text(encoding='utf-8')); conn.close()"
```

---

## Escopo Atual e Próximos Passos

Este starter entrega a gestão básica de eventos (`GET /api/events`, `POST /api/events`), interface web estática em `/`, banco SQLite preparado com as tabelas `events` e `registrations`, servidor MCP somente leitura e testes automatizados.

Os **endpoints de inscrições e cancelamentos** (`registrations`) **ainda não estão implementados** neste starter e compõem os próximos desafios planejados do workshop (veja detalhes em `task.md`).
