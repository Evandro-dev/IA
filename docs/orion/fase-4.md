# Orion · Fase 4

**4A validada com captura local. 4B e 4C validadas apenas como simulações.** A revisão 0010 foi ensaiada em ia_recovery_a581294d08ea antes do piloto. A intenção usa o UUID da outbox como chave estável. Cada emissão é transacional. Repetir a mesma intenção não produz mensagem adicional. O worker reserva, revalida estado, grava tentativa e transmite fora da transação. Alertas informativos preservam o destinatário original. As provas continuam condicionadas à versão da conta.

Timeout pós-envio leva a uncertain. Apenas falhas anteriores à aceitação são elegíveis a novas tentativas, com até três e espera exponencial. Em quota, respeitar Retry-After. Uma prova efêmera já enviada pelo adaptador HTTP simulado não é recriada para repetir um payload diferente com a mesma chave. Falha de credencial abre circuito por cinco minutos. A varredura recupera claimed abandonado e marca sending incerto. O administrador pode consultar o campo mail em GET /admin/metrics com estado, idade por timestamp, latência, circuitos e alertas.

Os testes usam MockTransport com hosts .invalid para Resend e Brevo. Webhooks foram exercitados por contrato interno em memória com assinatura, tolerância de 300 s, intenção, ID e deduplicação. Nenhum endpoint público ou credencial real. A assinatura do simulador não substitui as verificações específicas dos fornecedores. Para homologação ainda faltam contratos reais, política de retenção de pendências, monitoramento externo, credenciais e aprovação.

Em backend, com o ambiente isolado, passaram 27 testes em `python -m unittest tests.test_orion_mail tests.test_recovery tests.test_registration tests.test_public tests.test_federation tests.test_architecture_integrity`. Zero falhas ou ignorados na rodada final. Um teste deixou o circuito Redis ativo por falta de await na limpeza. Corrigida a espera. O piloto Chromium da [Fase 2](fase-2.md) completou cadastro, senha e recuperação incluindo contato alternativo. O Mailpit capturou 28 mensagens na amostra de inspeção, incluindo 17 prévias locais, todas com texto e HTML e sem script. Não há comprovação de entrega externa.

A restauração de `snapshot-20261227-190028-68b9f296` em ia_recovery_5ad0d3149f30 conferiu 22 tabelas, 362 linhas e cinco objetos. Em recuo, pausar o envio pelo procedimento da Fase 2, conservar a 0010 e reconciliar pendências antes de reiniciar. Não reativar workers antigos com novos estados.

## Arquivos desta fase

- `backend/app/config.py`
- `backend/app/invite.py`
- `backend/app/main.py`
- `backend/app/infra/identity_models.py`
- `backend/app/infra/mail.py`
- `backend/app/infra/mail_simulation.py`
- `backend/app/api/account.py`
- `backend/app/api/email.py`
- `backend/app/api/registration.py`
- `backend/app/services/mail_service.py`
- `backend/app/services/mail_dispatch.py`
- `backend/app/services/mail_delivery.py`
- `backend/app/services/mail_events.py`
- `backend/app/services/mail_templates.py`
- `backend/app/services/identity/registration.py`
- `backend/app/services/identity/challenges.py`
- `backend/app/services/identity/sessions.py`
- `backend/app/services/identity/recovery.py`
- `backend/app/services/identity/federation.py`
- `backend/app/services/identity/enrollment.py`
- `backend/tests/test_recovery.py`
- `backend/tests/test_registration.py`
- `backend/tests/test_orion_mail.py`
- `backend/migrations/versions/0010_mail_attempts.py`
- `docs/orion/fase-4.md`

[Decisões aprovadas](contratos.md) · [Reprodução da base em PowerShell](../audits/auth-mail-powershell.md). Testes locais sem exposição de segredos, envio externo, provedor real, publicação ou migração principal.
