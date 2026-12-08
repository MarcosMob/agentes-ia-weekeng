---
name: criar-endpoint
description: >-
  Use esta skill quando o usuário pedir para criar ou adicionar um novo endpoint
  HTTP na API FastAPI do gerenciador de eventos da Semana Acadêmica, seguindo o
  fluxo padrão de verificação de contrato/schema via MCP SQLite, criação de
  schemas Pydantic em app/schemas.py, implementação da rota em app/main.py,
  testes com pytest e validação final.
---

# Playbook: Criar Endpoint FastAPI

Fluxo padronizado para criar um novo endpoint no backend da aplicação **Gerenciador de Eventos da Semana Acadêmica**.

> **Conformidade obrigatória:** ao editar arquivos em `app/**/*.py`, siga integralmente as diretrizes de `.agents/rules/fastapi-rules.md` (tipagem Python 3.10+, Pydantic v2, SQL parametrizado em `app.db`, `fastapi.status`, docstrings e mensagens de erro em português).

## Passo a Passo

### 1. Verificar contrato e consultar schema real via MCP `sqlite`

Antes de escrever código, confirme o contrato do endpoint (método HTTP, rota, parâmetros, payload de entrada, resposta e códigos de erro) e inspecione o banco de dados:

- **Obrigatório para novas rotas que dependem do banco de dados:** consulte o schema real de `app.db` através do servidor MCP `sqlite` (`.agents/mcp_config.json`), executando `list_tables` e `describe_table` para cada tabela envolvida.
- Não presuma tabelas, colunas, tipos ou restrições sem antes confirmá-los no schema real via MCP `sqlite` (e, quando necessário, validar também as regras/restrições declaradas em `app/database.py`).

### 2. Criar ou atualizar schemas Pydantic em `app/schemas.py`

- Defina os modelos de entrada, atualização e/ou resposta necessários em `app/schemas.py` usando **Pydantic v2** (`BaseModel`, `Field`, `ConfigDict`, validadores v2).
- Use tipagem moderna do Python 3.10+ e garanta validações coerentes com o contrato e o schema verificados no Passo 1.

### 3. Implementar a rota em `app/main.py`

- Adicione o endpoint em `app/main.py` declarando `response_model` (quando aplicável) e `status_code` via `fastapi.status`.
- Utilize exclusivamente **SQL parametrizado** (`?` ou `:campo`) para acesso ao SQLite (`app.db`), com gerenciamento seguro de conexões e transações.
- Escreva a docstring da rota e todas as mensagens de erro (`HTTPException(status_code=..., detail=...)`) em português, sem expor stack traces ou detalhes internos.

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
- **Execução explícita obrigatória:** mesmo com o hook `.agents/hooks.json` configurado, a execução explícita de `pytest -v` neste passo continua obrigatória, pois o hook **não captura todas as edições** (corresponde apenas às ferramentas listadas no matcher, não cobrindo alterações feitas via `run_command`).

## Critério de Conclusão

- [ ] Contrato verificado e schema real de `app.db` consultado obrigatoriamente via MCP `sqlite` (`list_tables` e `describe_table`) para novas rotas dependentes do banco.
- [ ] Schemas Pydantic v2 definidos em `app/schemas.py`.
- [ ] Rota implementada em `app/main.py` seguindo `.agents/rules/fastapi-rules.md`.
- [ ] Pelo menos dois testes criados (sucesso e erro).
- [ ] `pytest -v` executado com aprovação total.

## Hooks de Ciclo de Vida (`.agents/hooks.json`)

O repositório configura o hook de ciclo de vida `auto-pytest` em `.agents/hooks.json` apoiado por `.agents/scripts/auto_pytest.py`:

- **Evento:** `PostToolUse`
- **Matcher:** `write_to_file|replace_file_content|write_file|edit_file` (cobre os nomes da IDE e do CLI `agy 1.5.25`)
- **Handler:** `type: "command"`, `command: "python3 scripts/auto_pytest.py"`, `timeout: 60`
- **Contrato de saída:** o script executa `pytest -q` na raiz do repositório (usando o Python da `.venv` quando presente), envia a saída completa do `pytest` ao `stderr` e emite `{"overwriteResult": "..."}` no `stdout` para tornar o resultado (PASSOU ou FALHOU) visível imediatamente na resposta da ferramenta.

### Limitações e Observações Práticas (`agy 1.5.25`)

- **Cobertura parcial de edições:** o hook **não captura todas as edições** feitas no workspace — ele corresponde apenas às ferramentas configuradas no matcher (não cobre, por exemplo, modificações via `run_command`). Portanto, a execução explícita de `pytest -v` no Passo 5 permanece obrigatória.
- **Diretório de trabalho (`cwd`) no `agy 1.5.25`:** o runtime executa `command` no diretório onde `hooks.json` reside (`.agents/`); por isso, `scripts/auto_pytest.py` resolve explicitamente a raiz do projeto via `Path(__file__).resolve().parent.parent.parent`.
- **Como agir quando o hook sinalizar falha:** analise o resumo exibido no resultado da ferramenta (e o log completo em `stderr`), execute `pytest -v` na raiz do repositório para diagnóstico detalhado e corrija o código ou os testes antes de concluir a tarefa.
- **Portabilidade para Windows nativo (`cmd /c`):** como o handler já é um script Python, basta usar `python scripts/auto_pytest.py` caso o executável `python3` não esteja disponível no `PATH` do Windows.
- **`PreToolUse`:** trata-se de extensão opcional e **não** está incluída na configuração do repositório.
