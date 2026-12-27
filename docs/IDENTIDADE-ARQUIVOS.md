# Inventário da etapa de identidade e navegação

Em 27/12/2026 foram identificados **52 arquivos novos** e **41 modificados**. Nenhum dos 150 arquivos do checkpoint local `identity-976fb469ae.zip` foi retirado. A comparação desconsidera diferenças entre LF e CRLF. As exclusões já existentes no Git antes da etapa ficam fora desta contagem. Não são listados artefatos de build, relatórios temporários, dados de usuário ou segredos.

Arquivos compartilhados aparecem uma vez pela responsabilidade predominante. Consulte [contratos, critérios de saída e limitações](IDENTIDADE.md) e [dependências](DEPENDENCIAS.md).

## Dependências comuns

Adicionar validação, fusos, cliente OIDC, roteamento e componentes de menu com versões e hashes reproduzíveis.

| Arquivo | Alteração |
| --- | --- |
| [`backend/pyproject.toml`](../backend/pyproject.toml) | Modificado |
| [`backend/requirements-dev.txt`](../backend/requirements-dev.txt) | Modificado |
| [`backend/requirements.txt`](../backend/requirements.txt) | Modificado |
| [`backend/uv.lock`](../backend/uv.lock) | Modificado |
| [`frontend/package-lock.json`](../frontend/package-lock.json) | Modificado |
| [`frontend/package.json`](../frontend/package.json) | Modificado |

## F1 · Núcleo da identidade

Preservar credenciais e identificadores, verificar sessão, senha e CSRF e propagar revogação ao stream.

| Arquivo | Alteração |
| --- | --- |
| [`backend/.env.example`](../backend/.env.example) | Modificado |
| [`backend/app/api/auth.py`](../backend/app/api/auth.py) | Criado |
| [`backend/app/api/boundary.py`](../backend/app/api/boundary.py) | Modificado |
| [`backend/app/auth.py`](../backend/app/auth.py) | Modificado |
| [`backend/app/config.py`](../backend/app/config.py) | Modificado |
| [`backend/app/domain/contracts.py`](../backend/app/domain/contracts.py) | Modificado |
| [`backend/app/infra/models.py`](../backend/app/infra/models.py) | Modificado |
| [`backend/app/manage.py`](../backend/app/manage.py) | Modificado |
| [`backend/app/services/identity/__init__.py`](../backend/app/services/identity/__init__.py) | Criado |
| [`backend/app/services/identity/credentials.py`](../backend/app/services/identity/credentials.py) | Criado |
| [`backend/app/services/identity/sessions.py`](../backend/app/services/identity/sessions.py) | Criado |
| [`backend/app/services/stream.py`](../backend/app/services/stream.py) | Modificado |
| [`backend/migrations/env.py`](../backend/migrations/env.py) | Modificado |
| [`backend/migrations/versions/0005_account_identity.py`](../backend/migrations/versions/0005_account_identity.py) | Criado |
| [`backend/tests/test_identity.py`](../backend/tests/test_identity.py) | Criado |

## F2 · Cadastro e recuperação

Validar endereços, convites, provas e aceite, separar a entrega do correio do cadastro e permitir o piloto local.

| Arquivo | Alteração |
| --- | --- |
| [`backend/app/api/email.py`](../backend/app/api/email.py) | Criado |
| [`backend/app/api/registration.py`](../backend/app/api/registration.py) | Criado |
| [`backend/app/domain/identity.py`](../backend/app/domain/identity.py) | Criado |
| [`backend/app/infra/identity_models.py`](../backend/app/infra/identity_models.py) | Criado |
| [`backend/app/infra/mail.py`](../backend/app/infra/mail.py) | Criado |
| [`backend/app/invite.py`](../backend/app/invite.py) | Criado |
| [`backend/app/services/identity/challenges.py`](../backend/app/services/identity/challenges.py) | Criado |
| [`backend/app/services/identity/registration.py`](../backend/app/services/identity/registration.py) | Criado |
| [`backend/app/services/mail_delivery.py`](../backend/app/services/mail_delivery.py) | Criado |
| [`backend/app/worker.py`](../backend/app/worker.py) | Modificado |
| [`backend/migrations/versions/0006_email_proofs.py`](../backend/migrations/versions/0006_email_proofs.py) | Criado |
| [`backend/tests/test_registration.py`](../backend/tests/test_registration.py) | Criado |
| [`frontend/src/app/Login.tsx`](../frontend/src/app/Login.tsx) | Modificado |
| [`frontend/src/features/auth/Access.tsx`](../frontend/src/features/auth/Access.tsx) | Criado |
| [`frontend/src/features/auth/Fields.tsx`](../frontend/src/features/auth/Fields.tsx) | Criado |
| [`frontend/src/features/auth/options.ts`](../frontend/src/features/auth/options.ts) | Criado |
| [`frontend/src/features/auth/proof.ts`](../frontend/src/features/auth/proof.ts) | Criado |
| [`ops/compose.mailpit.yaml`](../ops/compose.mailpit.yaml) | Criado |

## F3 · Conta e configurações

Manter perfil, endereço, credenciais, preferências e revisão das sessões sem desmontar a conversa.

| Arquivo | Alteração |
| --- | --- |
| [`backend/app/api/account.py`](../backend/app/api/account.py) | Criado |
| [`backend/app/api/preferences.py`](../backend/app/api/preferences.py) | Modificado |
| [`frontend/src/features/account/Account.tsx`](../frontend/src/features/account/Account.tsx) | Criado |
| [`frontend/src/features/auth/useSession.ts`](../frontend/src/features/auth/useSession.ts) | Criado |
| [`frontend/src/features/settings/Settings.tsx`](../frontend/src/features/settings/Settings.tsx) | Criado |

## F4 · Estrutura, navegação e chat

Centralizar as rotas da SPA, separar o envio do controle de histórico, validar contratos do cliente e preservar rascunhos.

| Arquivo | Alteração |
| --- | --- |
| [`backend/app/main.py`](../backend/app/main.py) | Modificado |
| [`frontend/src/app/App.tsx`](../frontend/src/app/App.tsx) | Modificado |
| [`frontend/src/features/chat/ChatPane.tsx`](../frontend/src/features/chat/ChatPane.tsx) | Criado |
| [`frontend/src/features/chat/Composer.tsx`](../frontend/src/features/chat/Composer.tsx) | Modificado |
| [`frontend/src/features/chat/submitTurn.ts`](../frontend/src/features/chat/submitTurn.ts) | Criado |
| [`frontend/src/features/chat/useChat.ts`](../frontend/src/features/chat/useChat.ts) | Modificado |
| [`frontend/src/features/chat/useChatRoute.ts`](../frontend/src/features/chat/useChatRoute.ts) | Criado |
| [`frontend/src/main.tsx`](../frontend/src/main.tsx) | Modificado |
| [`frontend/src/shared/api.ts`](../frontend/src/shared/api.ts) | Modificado |
| [`frontend/vite.config.ts`](../frontend/vite.config.ts) | Modificado |

## F5 · Barra lateral e busca

Reutilizar a lista de conversas e ações em projetos, navegar com teclado e toque e centralizar os tokens visuais.

| Arquivo | Alteração |
| --- | --- |
| [`backend/app/api/projects.py`](../backend/app/api/projects.py) | Criado |
| [`frontend/src/features/conversations/ConversationMenu.tsx`](../frontend/src/features/conversations/ConversationMenu.tsx) | Criado |
| [`frontend/src/features/conversations/History.tsx`](../frontend/src/features/conversations/History.tsx) | Criado |
| [`frontend/src/features/conversations/Search.tsx`](../frontend/src/features/conversations/Search.tsx) | Criado |
| [`frontend/src/features/conversations/useConversationList.ts`](../frontend/src/features/conversations/useConversationList.ts) | Criado |
| [`frontend/src/features/projects/useProjects.ts`](../frontend/src/features/projects/useProjects.ts) | Criado |
| [`frontend/src/features/sidebar/ProfileMenu.tsx`](../frontend/src/features/sidebar/ProfileMenu.tsx) | Criado |
| [`frontend/src/features/sidebar/Sidebar.tsx`](../frontend/src/features/sidebar/Sidebar.tsx) | Criado |
| [`frontend/src/features/sidebar/preferences.ts`](../frontend/src/features/sidebar/preferences.ts) | Criado |
| [`frontend/src/shared/Confirm.tsx`](../frontend/src/shared/Confirm.tsx) | Criado |
| [`frontend/src/shared/Dialog.tsx`](../frontend/src/shared/Dialog.tsx) | Modificado |
| [`frontend/src/styles.css`](../frontend/src/styles.css) | Modificado |

## F6 · Áreas de trabalho

Separar rotas de projetos, memória e conversas. Distinguir armazenamento, biblioteca e tarefas e resolver conflitos de memória.

| Arquivo | Alteração |
| --- | --- |
| [`backend/app/api/library.py`](../backend/app/api/library.py) | Modificado |
| [`backend/app/api/memory.py`](../backend/app/api/memory.py) | Criado |
| [`frontend/src/features/Library.tsx`](../frontend/src/features/Library.tsx) | Modificado |
| [`frontend/src/features/MemoryPanel.tsx`](../frontend/src/features/MemoryPanel.tsx) | Modificado |
| [`frontend/src/features/Tasks.tsx`](../frontend/src/features/Tasks.tsx) | Modificado |
| [`frontend/src/features/Workspace.tsx`](../frontend/src/features/Workspace.tsx) | Modificado |

## F7 · Federação

Manter identidade externa separada da conta local, com vínculo explícito, validação OIDC e testes sem rede.

| Arquivo | Alteração |
| --- | --- |
| [`backend/app/api/identities.py`](../backend/app/api/identities.py) | Criado |
| [`backend/app/infra/oidc.py`](../backend/app/infra/oidc.py) | Criado |
| [`backend/app/services/identity/federation.py`](../backend/app/services/identity/federation.py) | Criado |
| [`backend/migrations/versions/0007_external_identities.py`](../backend/migrations/versions/0007_external_identities.py) | Criado |
| [`backend/tests/test_federation.py`](../backend/tests/test_federation.py) | Criado |
| [`frontend/src/features/auth/Providers.tsx`](../frontend/src/features/auth/Providers.tsx) | Criado |

## F8 · Verificação e operação

Documentar configuração, medir custos, verificar migrações e testar frontend, API e serviços locais em conjunto.

| Arquivo | Alteração |
| --- | --- |
| [`README.md`](../README.md) | Modificado |
| [`backend/README.md`](../backend/README.md) | Modificado |
| [`docs/ARQUITETURA.md`](../docs/ARQUITETURA.md) | Modificado |
| [`docs/CONTINUIDADE.md`](../docs/CONTINUIDADE.md) | Modificado |
| [`docs/DEPENDENCIAS.md`](../docs/DEPENDENCIAS.md) | Modificado |
| [`docs/IDENTIDADE-ARQUIVOS.md`](../docs/IDENTIDADE-ARQUIVOS.md) | Criado |
| [`docs/IDENTIDADE.md`](../docs/IDENTIDADE.md) | Criado |
| [`frontend/README.md`](../frontend/README.md) | Modificado |
| [`frontend/e2e/fullstack.ts`](../frontend/e2e/fullstack.ts) | Modificado |
| [`frontend/e2e/navigation.spec.ts`](../frontend/e2e/navigation.spec.ts) | Criado |
| [`frontend/e2e/pilot.ts`](../frontend/e2e/pilot.ts) | Criado |
| [`frontend/e2e/workspace.spec.ts`](../frontend/e2e/workspace.spec.ts) | Modificado |
| [`ops/check_load.py`](../ops/check_load.py) | Criado |
| [`ops/check_migrations.py`](../ops/check_migrations.py) | Modificado |
| [`ops/sample_asgi.py`](../ops/sample_asgi.py) | Criado |
