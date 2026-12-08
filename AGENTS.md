# AGENTS.md — Gerenciador de Eventos da Semana Acadêmica

Guia de contexto e diretrizes para agentes de IA atuando neste repositório (`agentes-ia-weekeng`).

## Visão Geral do Projeto

Aplicação para gerenciamento de eventos da **Semana Acadêmica**, desenvolvida de forma incremental ao longo das etapas do workshop.

### Stack Definida

- **Linguagem:** Python 3.10+
- **Backend / API:** FastAPI
- **Banco de dados:** SQLite local (`app.db`)
- **MCP:** Servidor MCP SQLite somente leitura (`mcp_server/sqlite_mcp.py`, SDK `mcp>=1,<2`)
- **Frontend:** HTML, CSS e JavaScript puros (sem frameworks ou bundlers)
- **Testes:** `pytest` + `httpx`

## Estado Atual do Repositório

Arquivos principais presentes neste momento:

- `README.md` — documentação completa do projeto (setup Linux/Windows, execução, arquitetura do starter e carga de dados de exemplo)
- `task.md` — especificação estruturada do starter, requisitos entregues, critérios de aceite e próximos desafios planejados
- `.gitignore` — exclusões de versionamento (`.env`, `.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, `app.db` e arquivos auxiliares WAL/SHM/journal)
- `AGENTS.md` — este documento de contexto e governança do projeto
- `requirements.txt` — dependências do projeto (`fastapi`, `uvicorn`, `pydantic>=2,<3`, `pytest`, `httpx`, `mcp>=1,<2`)
- `dados_exemplo.sql` — script SQL idempotente com cenários de exemplo para o banco SQLite
- `app/__init__.py`, `app/database.py`, `app/schemas.py`, `app/main.py` — backend FastAPI com persistência em SQLite (`events` e `registrations`), rotas `GET /api/events` e `POST /api/events`, e montagem de `StaticFiles` em `/` após as rotas da API
- `static/index.html` — interface web responsiva em HTML, CSS e JavaScript puros (listagem e cadastro de eventos com renderização segura contra XSS)
- `mcp_server/__init__.py`, `mcp_server/sqlite_mcp.py` — servidor MCP SQLite somente leitura (`sqlite-readonly`)
- `tests/__init__.py`, `tests/test_events.py`, `tests/test_sqlite_mcp.py` — suíte de testes automatizados com `pytest` e `httpx`
- `.agents/rules/fastapi-rules.md` — diretrizes obrigatórias para `app/**/*.py`
- `.agents/skills/criar-endpoint/SKILL.md` — playbook padronizado para criação de endpoints
- `.agents/agents/dev-backend.md` — instruções do subagente de backend (`inheritMcp: true`)
- `.agents/agents/qa-reviewer.md` — instruções do subagente de revisão de QA (`inheritMcp: false`)
- `.agents/mcp_config.json` — registro do servidor MCP `sqlite`
- `.agents/hooks.json` e `.agents/scripts/auto_pytest.py` — hook de ciclo de vida `auto-pytest` (`PostToolUse` para `write_to_file|replace_file_content|write_file|edit_file`)

Ainda **não foram implementados** nesta etapa (previstos para etapas futuras):

- Endpoints de inscrições e cancelamentos (`registrations`) e sua integração na interface web

## Escopo Progressivo e Governança de Agentes

Este projeto segue uma construção **progressiva**, organizada por etapas/branches:

- Respeite estritamente o escopo da etapa solicitada; não implemente módulos ou rotas antes de serem pedidos.
- Antes de editar ou referenciar qualquer arquivo, verifique o que realmente existe no workspace.
- Mantenha a solução simples e aderente à stack definida, sem introduzir bibliotecas, ORMs ou frameworks não solicitados.
- Documentação, docstrings e mensagens voltadas ao usuário ou retornadas pela API devem ser escritas em **português**.
- Todos os arquivos em `app/**/*.py` devem seguir integralmente `.agents/rules/fastapi-rules.md`.

### Servidor MCP SQLite (`sqlite`) e Subagentes

- **Consulta obrigatória ao schema:** antes de implementar ou alterar **novas rotas que dependem do banco de dados**, consulte obrigatoriamente o servidor MCP `sqlite` usando `list_tables` e `describe_table` para inspecionar as tabelas e colunas reais de `app.db`.
- **Configuração em `.agents/mcp_config.json`:** o servidor `sqlite` está configurado com `"command": "python3"` e `"args": ["mcp_server/sqlite_mcp.py"]`. Em ambientes Windows, utilize o executável Python do ambiente reconhecido pelo runtime (por exemplo `python` ou o caminho do Python da `.venv`); em ambientes virtuais, garanta que o interpretador Python acionado tenha o SDK `mcp` instalado.
- **Isolamento de privilégios nos subagentes:**
  - `dev-backend` possui `inheritMcp: true` (acesso habilitado ao servidor MCP `sqlite` somente leitura).
  - `qa-reviewer` possui `inheritMcp: false` (revisão isolada em modo leitura sem acesso herdado ao servidor MCP).

### Hook de Ciclo de Vida (`auto-pytest`)

- O arquivo `.agents/hooks.json` configura o hook `auto-pytest` no evento `PostToolUse` com `matcher: "write_to_file|replace_file_content|write_file|edit_file"`, `timeout: 60` e handler `python3 scripts/auto_pytest.py` (sem `PreToolUse`, que é extensão opcional).
- O script `.agents/scripts/auto_pytest.py` resolve automaticamente a raiz do repositório (contornando o `cwd` em `.agents/` do `agy 1.5.25`) e o Python da `.venv`, envia a saída do `pytest -q` para `stderr` e retorna `{"overwriteResult": ...}` no `stdout` para feedback visível de aprovação ou falha. Em Windows nativo, use `python` caso `python3` não esteja no `PATH`.
- **Cobertura limitada:** o hook corresponde **apenas** às ferramentas listadas no matcher e **não captura todas as edições** (como alterações feitas via `run_command`). Portanto, a execução explícita de `pytest -v` na raiz do repositório continua obrigatória.

## Comandos

- **Executar a API em modo desenvolvimento:**
  ```bash
  uvicorn app.main:app --reload
  ```
- **Executar a suíte de testes:**
  ```bash
  pytest -v
  ```
- **Inicializar/popular o banco SQLite local (`app.db`):**
  ```bash
  python3 -c "from app.database import init_db, seed_data; init_db(); seed_data()"
  ```
