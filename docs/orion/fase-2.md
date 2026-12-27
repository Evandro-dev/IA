# Orion · Fase 2

**Implementado e validado localmente.** Revisão 0008 ensaiada em ia_orion_check_323e após restaurar o snapshot 0007 do piloto. A base ia_test também foi copiada e restaurada em separado antes de receber a revisão. O índice lower(username) protege unicidade sem reescrever os titulares. A nova tabela de inscrições pendentes expira. A conta só é ativada após prova com o navegador de origem. O login tem continuação local uniforme. A credencial continua Argon2id e a lista local foi ampliada, ainda sem corpus completo de senhas comprometidas.

Passaram 16 testes de API e integração, zero ignorados ou falhas na rodada final. Em backend com o ambiente isolado, executar `python -m unittest tests.test_public tests.test_registration tests.test_identity`. TypeScript, ty e Alembic check passaram. No primeiro ensaio uma senha inválida consumia o limite de envio. A validação passou a preceder esse limite e o teste de regressão passou.

O piloto Chromium na 48081 exercitou inscrição pública, confirmação, perfil, senha, sessões, armazenamento e recuperação. A outbox registrou uma inscrição, um reset e dois avisos aceitos localmente. Imagens finais previstas na Fase 7. O ensaio posterior `snapshot-20261227-185104-bae0ef41` da 0008 restaurou 19 tabelas, 277 linhas e cinco objetos sem divergências.

Na raiz, após os pré-requisitos da auditoria, usar `$orion = $pilot + @('-f','ops/compose.orion.yaml','--profile','dev-mail')` e `docker @orion up -d --no-deps --build --wait --wait-timeout 180 mailpit api worker` apenas na validação já migrada. Em frontend, executar `node e2e/pilot.ts`. Para interromper, `docker @orion stop --timeout 100 worker api mailpit`. Em recuo, fechar as inscrições com REGISTRATION_ENABLED=false, suspender o worker da versão candidata e conservar tabelas. A instalação principal segue na 0007.

## Arquivos desta fase

- `backend/app/api/account.py`
- `backend/app/api/auth.py`
- `backend/app/api/email.py`
- `backend/app/api/registration.py`
- `backend/app/config.py`
- `backend/app/infra/models.py`
- `backend/app/infra/identity_models.py`
- `backend/app/infra/mail.py`
- `backend/app/services/identity/names.py`
- `backend/app/services/identity/enrollment.py`
- `backend/app/services/identity/registration.py`
- `backend/app/services/identity/challenges.py`
- `backend/app/services/identity/credentials.py`
- `backend/app/services/identity/limits.py`
- `backend/app/services/mail_delivery.py`
- `backend/migrations/versions/0008_public_signup.py`
- `backend/tests/test_public.py`
- `frontend/src/app/Login.tsx`
- `frontend/src/features/auth/Signup.tsx`
- `frontend/src/features/auth/Access.tsx`
- `frontend/src/features/auth/options.ts`
- `frontend/src/features/auth/proof.ts`
- `frontend/e2e/fullstack.ts`
- `frontend/e2e/pilot.ts`
- `ops/compose.orion.yaml`
- `docs/orion/fase-2.md`

[Decisões aprovadas](contratos.md) · [Reprodução da base em PowerShell](../audits/auth-mail-powershell.md). Testes locais sem exposição de segredos, envio externo, provedor real, publicação ou migração principal.
