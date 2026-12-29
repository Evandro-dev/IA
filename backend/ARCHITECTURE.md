# Arquitetura do backend do Orion

O backend funciona como um monólito modular. API, CLI e worker reutilizam os serviços. Cada processo abre e fecha seus próprios clientes. O frontend e o histórico de migrations continuam independentes dessa organização.

## Onde alterar

| Responsabilidade | Diretório de `backend/app/` |
|---|---|
| Composição da API, CLI e loop do worker | `entrypoints/` |
| Configuração, ciclo de vida dos clientes, dependências FastAPI, cookies, CORS, erros e segurança HTTP | `core/` e `core/middlewares/` |
| Transporte, roteamento, paginação e streaming | `api/{identity,workspace,ai,admin}/`, `api/router.py`, `api/streaming.py` |
| Entradas e saídas Pydantic | `schemas/{identity,workspace,ai,admin}/` e `schemas/common.py` |
| Casos de uso, transações e tradução de falhas de integridade | `services/{identity,workspace,ai,admin,storage,mail}/` |
| Processamento de tarefas e monitoramento | `services/jobs.py`, `services/monitoring.py` |
| Valores, erros, formatos e contratos independentes de transporte e persistência | `domain/` |
| Base declarativa, engine e fábrica de sessões assíncronas | `db/base.py`, `db/session.py` |
| Mapeamento de agregados e registro integral do metadata | `db/models/` |
| Consultas, gravação, auditoria, bloqueios e filtros de proprietário | `db/repositories/` |
| GitHub, OIDC, correio e Redis | `infra/` |
| Integração da IA, simulação local e metadados | `ai/` e `ai/metadata/` |
| Decisões sobre ferramentas, modelos e avaliação | `policies/` |

## Como evoluir um caso de uso

1. Defina o contrato de entrada e saída. Preserve validação, tratamento de campos ausentes, segredos e formato dos erros. Um objeto que circula apenas entre o adapter e o provedor fica junto do adapter.
2. Registre a rota no subdomínio adequado. O prefixo `/api/v1` é aplicado uma vez em `api/router.py`. Rotas administrativas passam por `require_admin`. Saúde, SPA e assets ficam fora desse prefixo.
3. Receba `RT` e `User` quando necessários. Limite o uso de `DB` a leituras breves. Serviços recebem `Runtime`, `Principal` e dados do caso de uso. O worker e a CLI não dependem de uma requisição HTTP.
4. Abra a transação no serviço com `async with rt.db.begin() as db`. Compartilhe a mesma sessão com os repositórios envolvidos. Eles são módulos com funções tipadas por agregado. Confirmação, rollback e pontos de flush pertencem ao caso de uso. Os modelos mapeiam atributos e restrições. Evite consultas implícitas em propriedades.
5. Aplique filtros de proprietário e visibilidade antes de devolver dados. Em alterações concorrentes, preserve a ordem dos bloqueios, a versão esperada e os efeitos de auditoria. A comparação de sessão considera também o token apresentado quando há rotação simultânea.
6. Acrescente casos de sucesso, acesso entre contas, concorrência e falha parcial. O exemplo de referência é `api/identity/preferences.py` → `services/identity/preferences.py` → `db/repositories/accounts.py` e `audit.py`. Veja `tests/test_repositories.py`.

## Contratos que exigem atenção

- `core/runtime.py` registra o encerramento de cada cliente logo após a criação. As liberações seguem a ordem inversa, inclusive quando a inicialização é parcial ou outra liberação falha. Em `/health/ready`, o Redis responde antes da primeira consulta para evitar reter uma conexão do PostgreSQL durante a espera.
- `core/security.py` concentra a verificação CSRF e o cálculo dos resumos usados na autenticação. Os cabeçalhos HTTP ficam em `core/middlewares/headers.py`. Em `core/`, apenas `dependencies.py` importa serviços para a injeção de dependências.
- O middleware externo protege origem, limites e cabeçalhos antes de Trusted Host e CORS. A política de origem e a validação CSRF têm funções distintas. Preserve `no-store` no HTML, nos erros e nas respostas da API.
- Enquanto uma resposta SSE permanece aberta, o serviço verifica a sessão e a conversa com leituras curtas. O transporte fecha o iterador ao desconectar. Os adapters de IA recebem interfaces de leitura de `domain/references.py`.
- O armazenamento distingue o objeto local das referências remotas. O bloqueio transacional protege cota, deduplicação e remoção do último vínculo. O envio de anexos continua sob demanda.
- `db/models/__init__.py` importa os agregados e exporta `metadata` para `migrations/env.py`. Registre novos modelos ali. Verifique tabelas, chaves, índices parciais e índices GIN. Uma movimentação de código deve passar por `alembic check` sem produzir nova revisão.
- Os contratos em `tests/contracts/` registram a referência anterior à reorganização. O OpenAPI contém quatro identificadores públicos derivados dos caminhos originais. `api/openapi.py` conserva esses nomes e seus respectivos $ref. Revise qualquer diferença antes de atualizar as referências.

## Validação incremental

Use o ambiente isolado do [guia do backend](README.md#integração-e-navegador). O banco de integração deve se chamar `ia_test`. Configure um Redis exclusivo. Desative a OpenAI. Os testes de integração escrevem apenas dados sintéticos nesse ambiente.

Execute em `backend/` após cada alteração.

```powershell
uv lock --check
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked ty check
uv run --locked pytest -q tests/test_architecture_integrity.py tests/test_contracts.py
uv run --locked pytest -q tests
uv run --locked alembic current
uv run --locked alembic check
```

Confira a ausência de testes de integração ignorados. Para validar o frontend já compilado, execute `uv run --locked python -m tests.browser`. A verificação de persistência da raiz com `python ops/check_stack.py` cria uma conta de teste e reinicia apenas o projeto `ia-validation`. Execute-a separadamente de outras suítes que utilizem esse PostgreSQL ou Redis.

## Operação local

- API em `app.entrypoints.main:app`, worker em `python -m app.entrypoints.worker` e CLI em `python -m app.entrypoints.manage`.
- O diretório de referência é `backend/`, calculado em `core/config.py`. As configurações locais usam o arquivo dessa pasta e os diretórios de segredos definidos por ambiente. A montagem de arquivos do frontend resolve `frontend/dist` a partir da mesma raiz.
- O perfil HTTPS monta `ops/serve_social.py` no container da API. Atualize as imagens e o script na mesma entrega. Para reverter, use imagens e scripts da mesma revisão. Reutilize os volumes existentes. A reorganização mantém o esquema `0012` e não requer downgrade.
- Validação simulada de um provedor externo não confirma a autenticação ou entrega real. Separe essa homologação dos testes offline.
