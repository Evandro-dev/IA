# Orion · Fase 6

**Conta e sessões validadas localmente. Exclusão adiada por decisão A-04.** O titular controla nome, exibição, fuso, e-mail principal e alternativo, senha e dispositivos. A nova edição privada de login explica as consequências, exige senha recente e confirmação booleana estrita. Reutiliza POST /auth/reauthenticate com purpose username e PATCH /me/username. A sessão é atualizada mesmo se a segunda etapa falhar. O cliente replica a mudança entre abas e evita usar o login como nome de exibição.

Identity inclui has_password. Contas simuladas sem senha recebem orientação para voltar ao provedor em vez de controles que dependem de uma senha inexistente. Podem encerrar outra sessão individualmente. Reautenticação social para vínculos tem cobertura de API. Gerenciamento externo em navegador, operações sensíveis com conta exclusivamente social e homologação de provedor real permanecem fora do piloto.

Aplicada a revisão 0011 no PostgreSQL do projeto ia-validation após o ensaio da [Fase 5](fase-5.md), check aprovado. Nenhuma nova migração, dependência, emissão externa ou requisito de DNS nesta etapa. Para recuar, manter a 0011, pausar o candidato e voltar à interface anterior compatível sem desfazer nomes já escolhidos.

Em backend passaram os 16 testes de `python -m unittest tests.test_public tests.test_social tests.test_identity tests.test_recovery`, sem falhas nem ignorados. Ruff lint, ty e TypeScript aprovados. O piloto Chromium completou cadastro, prova local Mailpit, perfil, mudança de login, senha, sessões, armazenamento, nova entrada por username, recuperação e gestão do contato alternativo. Capturas e regressão final na Fase 7. Não há rota, worker, captura ou teste de exclusão pendente até decisão sobre retenção e tombstones.

## Arquivos desta fase

- `backend/app/api/account.py`
- `backend/app/domain/contracts.py`
- `backend/app/services/identity/sessions.py`
- `backend/tests/test_social.py`
- `backend/tests/test_public.py`
- `frontend/src/shared/api.ts`
- `frontend/src/features/account/Account.tsx`
- `frontend/src/features/account/Username.tsx`
- `frontend/src/features/account/Devices.tsx`
- `frontend/src/features/account/Security.tsx`
- `frontend/src/features/auth/Providers.tsx`
- `frontend/src/features/sidebar/ProfileMenu.tsx`
- `frontend/e2e/navigation.spec.ts`
- `frontend/e2e/pilot.ts`
- `frontend/src/app/App.tsx`
- `frontend/src/features/auth/useSession.ts`
- `docs/orion/fase-6.md`

[Decisões aprovadas](contratos.md) · [Ambiente PowerShell](../audits/auth-mail-powershell.md) · [Piloto local](fase-2.md). Sem remoções, integração externa, envio para destinatários reais, publicação ou migração do banco principal.
