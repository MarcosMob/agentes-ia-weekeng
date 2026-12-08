---
name: criar-endpoint
description: >-
  Use esta skill quando o usuário pedir para criar ou adicionar um novo endpoint
  HTTP na API FastAPI do gerenciador de eventos da Semana Acadêmica, seguindo o
  fluxo padrão de verificação de contrato/schema, criação de schemas Pydantic em
  app/schemas.py, implementação da rota em app/main.py, testes com pytest e
  validação final.
---

# Playbook: Criar Endpoint FastAPI

Fluxo padronizado para criar um novo endpoint no backend da aplicação **Gerenciador de Eventos da Semana Acadêmica**.

> **Conformidade obrigatória:** ao editar arquivos em `app/**/*.py`, siga integralmente as diretrizes de `.agents/rules/fastapi-rules.md` (tipagem Python 3.10+, Pydantic v2, SQL parametrizado em `app.db`, `fastapi.status`, docstrings e mensagens de erro em português).

## Passo a Passo

### 1. Verificar contrato e schema de dados

Antes de escrever código, confirme o contrato do endpoint (método HTTP, rota, parâmetros, payload de entrada, resposta e códigos de erro) e o schema de dados:

- **Quando o MCP de SQLite estiver disponível:** consulte o schema das tabelas reais em `app.db` usando as ferramentas do servidor MCP.
- **Antes do MCP estar disponível:** verifique o schema já declarado no código do projeto (se existir) ou nos requisitos informados pelo usuário. Não presuma tabelas ou colunas que não tenham sido definidas.

### 2. Criar ou atualizar schemas Pydantic em `app/schemas.py`

- Defina os modelos de entrada, atualização e/ou resposta necessários em `app/schemas.py` usando **Pydantic v2** (`BaseModel`, `Field`, `ConfigDict`, validadores v2).
- Use tipagem moderna do Python 3.10+ e garanta validações coerentes com o contrato verificado no Passo 1.

### 3. Implementar a rota em `app/main.py`

- Adicione o endpoint em `app/main.py` declarando `response_model` (quando aplicável) e `status_code` via `fastapi.status`.
- Utilize exclusivamente **SQL parametrizado** para acesso ao SQLite (`app.db`).
- Escreva a docstring da rota e todas as mensagens de erro (`HTTPException(status_code=..., detail=...)`) em português.

### 4. Escrever cenários de teste (`pytest` + `httpx`)

Crie ou atualize os testes automatizados cobrindo **pelo menos dois cenários** para o novo endpoint:

1. **Cenário de sucesso:** requisição válida verificando o código de status esperado, o corpo da resposta e os efeitos persistidos (quando aplicável).
2. **Cenário de erro:** requisição inválida, recurso não encontrado ou violação de regra de negócio verificando o código HTTP adequado e a mensagem de erro em português.

### 5. Executar e validar a suíte de testes

Execute a suíte completa de testes para confirmar que o novo endpoint funciona e não introduziu regressões:

```bash
pytest -v
```

- Somente considere a tarefa concluída quando todos os testes passarem sem falhas.
- Se algum teste falhar, analise o traceback, corrija o problema e reexecute `pytest -v`.

## Critério de Conclusão

- [ ] Contrato e schema verificados (via MCP SQLite quando disponível, ou código/requisitos antes disso).
- [ ] Schemas Pydantic v2 definidos em `app/schemas.py`.
- [ ] Rota implementada em `app/main.py` seguindo `.agents/rules/fastapi-rules.md`.
- [ ] Pelo menos dois testes criados (sucesso e erro).
- [ ] `pytest -v` executado com aprovação total.

## Evolução Futura desta Skill

- **Quando o servidor MCP de SQLite for criado:** atualizar o **Passo 1** para **exigir obrigatoriamente** a consulta ao schema real do banco `app.db` via MCP antes de propor ou editar schemas e consultas SQL.
- **Quando houver hooks configurados no repositório:** documentar neste playbook quais hooks são disparados durante o fluxo (por exemplo, pré/pós-edição ou pós-execução), o que cada hook verifica e como agir caso um hook bloqueie ou sinalize erro.
