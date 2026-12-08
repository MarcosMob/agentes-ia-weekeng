# AGENTS.md — Gerenciador de Eventos da Semana Acadêmica

Guia de contexto e diretrizes para agentes de IA atuando neste repositório (`agentes-ia-weekeng`).

## Visão Geral do Projeto

Aplicação para gerenciamento de eventos da **Semana Acadêmica**, desenvolvida de forma incremental ao longo das etapas do workshop.

### Stack Definida

- **Linguagem:** Python 3.10+
- **Backend / API:** FastAPI
- **Banco de dados:** SQLite local (`app.db`)
- **Frontend:** HTML, CSS e JavaScript puros (sem frameworks ou bundlers)
- **Testes:** `pytest` + `httpx`

## Estado Atual do Repositório

O repositório está na etapa inicial de definição de contexto e regras. **Não presuma nem referencie arquivos de aplicação que ainda não existem.**

Arquivos versionados presentes neste momento:

- `README.md` — identificação inicial do repositório (`# agentes-ia-weekeng`)
- `.gitignore` — exclusões de versionamento
- `AGENTS.md` — este documento de contexto do projeto
- `.agents/rules/fastapi-rules.md` — regra específica para futuros arquivos Python em `app/**/*.py`

Ainda **não existem** neste momento: código-fonte da aplicação (`app/`), banco de dados (`app.db`), frontend, suíte de testes, skills, agentes adicionais ou outros arquivos de configuração.

## Escopo Progressivo

Este projeto segue uma construção **progressiva**, organizada por etapas/branches:

1. **Etapa atual (`workshop/01-contexto-rules`):** estabelecer apenas o contexto do projeto (`AGENTS.md`) e as regras iniciais de codificação (`.agents/rules/fastapi-rules.md`).
2. **Etapas futuras (ainda não implementadas):** criação incremental do backend FastAPI com persistência em SQLite (`app.db`), interface web em HTML/CSS/JS puro, testes automatizados com `pytest` e `httpx`, além de eventuais skills, agentes e configurações conforme solicitado em cada etapa.

### Diretrizes para o Agente

- Respeite estritamente o escopo da etapa atual; não crie código de aplicação, skills, agentes ou configurações antes de serem solicitados.
- Antes de editar ou referenciar qualquer arquivo, verifique o que realmente existe no workspace.
- Mantenha a solução simples e aderente à stack definida, sem introduzir bibliotecas, ORMs ou frameworks não solicitados.
- Documentação, docstrings e mensagens voltadas ao usuário ou retornadas pela API devem ser escritas em **português**.
- Quando arquivos em `app/**/*.py` passarem a existir, siga obrigatoriamente as diretrizes de `.agents/rules/fastapi-rules.md`.

## Comandos Futuros

> **Atenção:** Os comandos abaixo são previstos para etapas futuras e **ainda não funcionam** no estado atual do repositório, pois a aplicação (`app/main.py`) e os testes ainda não foram implementados.

- **Executar a API em modo desenvolvimento:**
  ```bash
  uvicorn app.main:app --reload
  ```
- **Executar a suíte de testes:**
  ```bash
  pytest -v
  ```
