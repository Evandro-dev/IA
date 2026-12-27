# Orion · Fase 5

**Validada localmente com provedores simulados.** A migração 0011 aceita contas e inscrições sem senha. Preserva UUIDs e credenciais legadas. Foi ensaiada em ia_recovery_5ad0d3149f30 com o backup da [Fase 4](fase-4.md), check Alembic aprovado e conteúdo das 22 tabelas conferido salvo a versão. Aplicada também em ia_test. Antes de recuar, bloquear novas inscrições sociais e manter código compatível com senha nula. Nunca fabricar senha ou reverter a restrição de nulidade sobre contas existentes.

Google e Microsoft mantêm OIDC com escopo openid, issuer e tenant fixos. GitHub usa OAuth Apps, ID numérico e PKCE, sem pedir e-mail. O endereço informado precisa de prova local independente mesmo se houver e-mail no provedor. Não há associação por endereço. Redis vincula a tentativa ao navegador por 300 s e a conclusão por 90 s. Reautenticação por identidade vinculada gira o segredo da sessão e permite gerenciar vínculos. Remoção revoga sessões correspondentes e protege o último método. Uma conta sem senha retorna ao provedor para recuperação.

Sob /api/v1, POST /auth/oidc/{google|microsoft}/start ou /auth/oauth/github/start recebe action login, link, reauthenticate ou register. GET no callback correspondente redireciona para confirmação sem token do provedor. POST /auth/oidc/complete conclui sessão ou vínculo. POST /auth/social/registration exige a autorização de cadastro e os dados pessoais e aceites da inscrição pública, sem senha. Retorna 202. GET /me/identities e DELETE /me/identities/{id} operam sobre a conta. Cadastro social e adaptador GitHub restritos a testes. Sem simulação na interface. Nenhum botão de serviço sem configuração no piloto.

Em backend, passaram 20 testes em `python -m unittest tests.test_social tests.test_federation tests.test_registration tests.test_recovery tests.test_public`, sem falha ou salto. Incluem callback repetido, expiração real no Redis, state, PKCE, redirect, claims, assinatura, tenant, colisão de e-mail, e-mail ausente ou não confiável, vinculação e último acesso. Ruff lint e ty aprovados. Sem nova dependência. Preservadas as edições locais de parênteses em except. As capturas do navegador local ficam na Fase 7. Não há evidência de homologação externa. Credenciais, consentimento, URLs definitivas, DNS e autorização continuam pendentes.

## Arquivos desta fase

- `backend/app/api/identities.py`
- `backend/app/api/registration.py`
- `backend/app/infra/identity_models.py`
- `backend/app/infra/models.py`
- `backend/app/infra/resources.py`
- `backend/app/infra/github.py`
- `backend/app/services/identity/enrollment.py`
- `backend/app/services/identity/registration.py`
- `backend/app/services/identity/credentials.py`
- `backend/app/services/identity/federation.py`
- `backend/migrations/versions/0011_social_signup.py`
- `backend/tests/test_social.py`
- `backend/tests/test_federation.py`
- `backend/tests/test_platform.py`
- `docs/orion/fase-5.md`

[Decisões aprovadas](contratos.md) · [Ambiente PowerShell](../audits/auth-mail-powershell.md) · [Piloto local](fase-2.md). Sem remoções, integração externa, envio para destinatários reais, publicação ou migração do banco principal.
