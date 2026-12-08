---
trigger: glob
globs: "app/**/*.py"
description: "Diretrizes de codificação Python 3.10+ e FastAPI para o backend do gerenciador de eventos da Semana Acadêmica: tipagem estática, Pydantic v2, SQL parametrizado em SQLite, constantes fastapi.status, docstrings e mensagens de erro em português."
---

# Regras de Backend Python e FastAPI (`app/**/*.py`)

Estas regras se aplicam a todos os módulos Python do backend sob `app/**/*.py` assim que a implementação da aplicação for iniciada.

## 1. Tipagem Estática (Python 3.10+)

- Anote explicitamente todos os parâmetros e tipos de retorno de funções, métodos e endpoints.
- Utilize a sintaxe nativa de tipagem do Python 3.10+ (`list[T]`, `dict[K, V]`, `tuple[...]`, `T | None`) em vez de equivalentes legados de `typing` (`List`, `Dict`, `Optional`, `Union`).
- Evite `Any` sempre que um tipo concreto, protocolo ou modelo Pydantic puder ser definido.

## 2. Modelos e Validação com Pydantic v2

- Utilize exclusivamente recursos e convenções do **Pydantic v2**:
  - `BaseModel`, `Field`, `ConfigDict`
  - `@field_validator` e `@model_validator`
  - `model_validate(...)` e `model_dump(...)`
- Não utilize APIs depreciadas do Pydantic v1 (`class Config`, `@validator`, `.dict()`, `.parse_obj()`).
- Defina schemas claros para entrada, atualização e resposta dos endpoints, informando `response_model` nas rotas sempre que houver corpo de resposta.

## 3. SQL Parametrizado com SQLite (`app.db`)

- Toda consulta SQL executada contra o banco SQLite local (`app.db`) **deve usar parâmetros vinculados** (`?` ou parâmetros nomeados `:campo`).
- **Nunca** construa instruções SQL por concatenação (`+`), `.format()` ou f-strings com dados externos ou variáveis dinâmicas, para prevenir SQL Injection.
- Garanta gerenciamento seguro de conexões e transações (uso de context managers e fechamento adequado) e trate violações de integridade de forma controlada.

## 4. Códigos de Status HTTP com `fastapi.status`

- Sempre importe e utilize constantes simbólicas de `fastapi.status` (por exemplo: `status.HTTP_200_OK`, `status.HTTP_201_CREATED`, `status.HTTP_204_NO_CONTENT`, `status.HTTP_400_BAD_REQUEST`, `status.HTTP_404_NOT_FOUND`, `status.HTTP_409_CONFLICT`, `status.HTTP_422_UNPROCESSABLE_ENTITY`).
- Não use inteiros literais (números mágicos como `200`, `201`, `404`) em `status_code` de rotas ou em `HTTPException`.

## 5. Docstrings e Mensagens de Erro em Português

- Escreva docstrings claras e objetivas em **português** para módulos, classes, funções públicas e rotas FastAPI.
- Todas as mensagens de erro retornadas pela API (`HTTPException(status_code=..., detail=...)` e erros de validação de domínio) devem estar em **português**, sendo claras, específicas e consistentes.
- Nunca exponha stack traces, consultas SQL ou detalhes internos de infraestrutura nas respostas de erro enviadas ao cliente.
