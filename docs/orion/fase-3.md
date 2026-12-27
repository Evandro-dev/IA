# Orion · Fase 3

**Validado localmente.** A revisão 0009 separa o endereço alternativo do principal em recovery_emails. Ensaiada em ia_recovery_bb649ca035b7 e bases de validação. A configuração fica em Conta após verificação do principal. O pedido de recuperação usa o endereço principal e a escolha do canal. O servidor resolve o destino e exige prova verificada. As rotas /me/recovery exigem sessão e as mudanças exigem senha recente. A troca encerra outras sessões e invalida autorizações anteriores. O alternativo nunca participa da consulta de login.

Passaram 13 testes em `python -m unittest tests.test_recovery tests.test_registration tests.test_public` no backend isolado. Zero falhas ou ignorados. Ruff, ty, TypeScript e Alembic check aprovados. O piloto da [Fase 2](fase-2.md) passou outra vez com adição, prova e remoção do endereço no navegador. Ele não imprime o destinatário. Comparação de tempo ainda sem amostra estatística. A conta social sem senha é assunto da Fase 5.

Backup privado `snapshot-20261227-185515-38c59d05` restaurado em ia_recovery_a581294d08ea. Conferidos 20 tabelas, 312 linhas e cinco objetos. Para recuar, suspender o correio e preservar contatos. Antes de operar um leitor antigo, invalidar provas pendentes de recuperação e impedir que o worker anterior processe as novas finalidades.

## Arquivos desta fase

- `backend/app/api/email.py`
- `backend/app/api/recovery.py`
- `backend/app/api/registration.py`
- `backend/app/main.py`
- `backend/app/services/identity/recovery.py`
- `backend/app/services/identity/challenges.py`
- `backend/app/infra/mail.py`
- `backend/app/infra/identity_models.py`
- `backend/migrations/versions/0009_recovery_email.py`
- `backend/tests/test_recovery.py`
- `frontend/src/features/account/Recovery.tsx`
- `frontend/src/features/account/Account.tsx`
- `frontend/src/features/auth/Access.tsx`
- `frontend/e2e/pilot.ts`
- `docs/orion/fase-3.md`

[Decisões aprovadas](contratos.md) · [Reprodução da base em PowerShell](../audits/auth-mail-powershell.md). Testes locais sem exposição de segredos, envio externo, provedor real, publicação ou migração principal.
