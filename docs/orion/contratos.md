# Orion · Fase 1 · Decisões e contratos

O proprietário aprovou o [diagnóstico de 27/12](../audits/auth-mail-baseline.md) e o plano incremental local. A-01, A-02, A-03 e A-05 aprovadas. A-04, A-06 a A-09 conforme limites abaixo. O histórico da Fase 0 registra o estado antes da aprovação.

## ADR 005 · Identidade e compatibilidade

O UUID de accounts nunca muda. Reaproveitar accounts.username com índice único sobre lower e data da última alteração. Não renomear legados em lote. O titular pode optar por trocar o login. Novos nomes gerados sem dados pessoais. A-05 permite 3 a 30 caracteres ASCII minúsculos, dígitos, hífen, ponto e sublinhado, pontas alfanuméricas, prefixo u_ e nomes de sistema reservados. Exibição privada, alteração com confirmação, senha recente, evento e 30 dias de intervalo.

## ADR 006 · Continuação neutra e cadastro

A-02 define a primeira etapa no cliente, sem consulta de existência. A senha aparece igualmente para todo identificador. Criar conta é explícito. Registro público por padrão com transporte configurado no ambiente local. REGISTRATION_ENABLED=false fecha até as rotas diretas. Produção permanece fechada. Preservar o piloto histórico por convite como opção separada. Uma inscrição pendente contém apenas verificador de senha, referência de política, versão dos textos, nome, destino e digest de vínculo de navegador com prazo. Confirmar exige link e o navegador que iniciou a inscrição para impedir ativação de senha pré-cadastrada por terceiro. Nenhuma sessão automática.

## ADR 007 · Credencial local

A-01 mantém Argon2id, rehash e limite de custo. Novas senhas têm 15 a 256 caracteres, NFC, espaços significativos e bloqueio local de valores comuns. Sem composição obrigatória ou trim no segredo. Legadas usam política original. Cadastro pede senha uma vez. Troca e reset preservam confirmação.

## ADR 008 · Recuperação

A-03 admite um contato verificado adicional separado de account_emails. Só o principal entra no login. Seleção genérica do canal na recuperação sem mostrar destinos. Sempre informar o e-mail principal. Somente o servidor resolve o destino e verifica de novo na emissão. Mudanças exigem reautenticação, versão de segurança, serialização, alerta aos endereços verificados e preservação de um canal principal. Provas de uso único e revogação das sessões no reset. Sem reset de senha inexistente.

## ADR 009 · Federação

A-08 restringe a homologação a testes simulados. Google e Microsoft OIDC. GitHub OAuth Apps com PKCE S256, ID numérico estável, escopo mínimo e e-mail verificado quando preciso. Estado por navegador, confirmação, TTL, consumo único, callback exato e segredo só no servidor. Não vincular por coincidência de e-mail. Proteger o último método sob lock da conta. Ausência de credencial configurada oculta o botão.

## ADR 010 · Orion Mail

A-07 mantém Mailpit local. MailService.enqueue recebe sessão da transação, finalidade, destinatário, conta/referência, expiração e intenção. Conteúdo de templates internos com HTML e texto. Reserva por SKIP LOCKED. Registrar tentativas, resultado e identificador externo sem corpo nem segredo. Fluxo queued → claimed → sending → accepted ou retry_scheduled, failed_permanent, uncertain. Antes de envio permitir cancelled e expired. Eventos autenticados podem indicar deferred, delivered, bounced ou complaint. Timeout ambíguo bloqueia novo envio automático. Repetir apenas falhas comprovadas antes da aceitação. Não misturar payload distinto sob a mesma chave do provedor. Simulações HTTP e eventos locais não comprovam entrega.

## ADR 011 · Exclusão

A-04 adia prazo, cancelamento e eliminação definitiva. Não disponibilizar rota, botão ou execução irreversível. Antes de habilitar, definir política, recuperação de tombstones posteriores à cópia, suspender login e sessões na confirmação, interromper trabalhos, preservar referências compartilhadas e provar a retomada do worker.

## ADR 012 · Privacidade

A-06 exclui MFA, SMS e passkeys desta entrega. A-09 mantém avisos versionados do piloto, sem aprovação jurídica para produção. Minimizar dados temporários, apagar inscrições vencidas, manter logs sem corpo, credencial, links e endereços. Backup privado sem promoção. Retenção jurídica, canal do titular, termos definitivos, serviços externos, DNS, produção e migração principal adiados.

## Contrato de evolução

Caminhos sob /api/v1. Escritas exigem origem explícita. Mutação autenticada exige sessão e X-CSRF-Token. Grant separado usa cookie HttpOnly e seu CSRF. Erros públicos com code e message. 400 prova inválida, 401 credencial, 403 política, 409 conflito, 422 entrada, 429 limite, 503 indisponibilidade.

| Operação | Entrada | Saída |
| --- | --- | --- |
| GET /auth/options | sem corpo | 200 com registration_mode closed, invite ou public, recovery_enabled, providers, version e documents |
| POST /auth/login | identifier ou username legado e password | 200 Identity e cookie |
| POST /auth/registration/start | no modo público full_name, email, password, accept_terms, read_privacy, version | 202 message uniforme |
| POST /auth/verification/resend | email e vínculo do navegador | 202 message uniforme |
| POST /auth/challenges/exchange | purpose e token | 200 next e csrf com cookie temporário |
| POST /auth/registration/complete | request_id e autorização de cadastro no modo público | 201 idempotente por grant e request_id |
| POST /auth/password/forgot | email principal e canal alternativo opcional | 202 message uniforme |
| POST /auth/password/reset | senha nova, confirmação e grant | 204 |
| POST /auth/reauthenticate | password e purpose, incluindo username e recovery | 200 Identity atualizada |
| PATCH /me/username | username e confirmação explícita | 200 Identity |
| GET /me/recovery | sessão | 200 com endereço alternativo verificado ou null |
| POST /me/recovery/start | email alternativo | 202 message |
| POST /me/recovery/complete | proof_csrf além da sessão | 204 |
| DELETE /me/recovery | sessão recentemente confirmada | 204 |

Compatibilidade com os demais [contratos 0007](../audits/auth-mail-inventory.md). Mudanças sociais e de transporte somente com testes locais isolados. Migrações a partir da 0007, com ensaio em cópia e reversão do aplicativo anterior quando compatível. A cada fase verificar backup, titularidade, versões, provas, acessibilidade e entrega local.

## Evidência da Fase 1

Oito decisões documentadas e schemas Zod de resposta em features/auth/contracts.ts. Dois testes de contrato em contracts.test.ts aprovados, zero falhas ou ignorados. TypeScript aprovado. Em frontend, executar `npm.cmd run test -- src/features/auth/contracts.test.ts` e `npm.cmd run typecheck`. Sem migração ou mudança de tela nesta fase. O navegador e os backups continuam os da Fase 0. A reversão desta fase remove apenas a adoção dos contratos. Nenhuma ação de provedor ou publicação autorizada.
