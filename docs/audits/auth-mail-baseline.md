# Orion AI · Fase 0 de identidade e Orion Mail

**27/12/2026 · Auditoria concluída. Aguardando a aprovação do diagnóstico e do plano pelo proprietário.**

A aplicação atual sustenta uma evolução incremental. O fluxo local por convite foi validado de ponta a ponta. **Abrir o cadastro exige alterar os contratos da API e do cliente, a máquina de estados de verificação e os controles de abuso.** A base atual ainda pressupõe senha local, um único endereço por titular e entrega SMTP simples. Ligar uma opção no Compose seria insuficiente.

[Inventário das tabelas, restrições, índices e rotas](auth-mail-inventory.md) · [Reprodução em PowerShell 5.1](auth-mail-powershell.md) · [Decisões pendentes](#decisões-do-proprietário) · [Capturas](#capturas)

## Escopo e preservação

Li o LEIA-ME, o dossiê v1.0, a especificação técnica v1.5 e o plano de implementação e homologação v1.0. O proprietário autorizou usar a v1.5 consolidada no lugar da v1.4 ausente. O dossiê orienta a comparação. O runbook condiciona a Fase 1 à revisão desta entrega. As aprovações da etapa anterior se referem ao produto existente. As opções A-01 a A-09 da Orion estão separadas abaixo.

- Origem local em `main`, commit `ec3ad3c15bf58474d53d576276467de3633783e2`. Branch criada para o trabalho em `orion/identidade-mail-v1.5`. Havia 13 arquivos modificados, 407 exclusões e 207 arquivos sem rastreamento em `git status --short -uall`, sem alterações no índice. Não há AGENTS.md no checkout. A versão executável depende dos arquivos locais ainda fora de um commit.
- O inventário privado `.tools/orion-f0-323e1b-tree.json` guarda os caminhos, estados e hashes de 221 arquivos presentes antes do relatório. O código histórico do Git e os ZIPs não foram restaurados. O registro da revisão anterior de configurações, relativo a `settings-3e455c5842.zip`, tinha 12 adições, 26 alterações e zero remoções no recorte de fontes e documentação. Essas mudanças pertencem à base auditada.
- A Fase 0 acrescenta apenas este relatório, os dois anexos Markdown e 12 capturas sintéticas em `docs/audits/auth-mail/`. Nenhum fonte, configuração, dependência ou migration foi modificado. Os arquivos de teste, snapshots privados e bancos restaurados ficam fora do Git. Não houve push ou publicação. Um checkout limpo do commit da auditoria sozinho não contém toda a modernização local.
- A instalação principal continuou em `127.0.0.1:8000` com cadastro fechado, recuperação desligada e zero provedores sociais anunciados. A imagem principal serve um HTML anterior ao build local. O HTML do piloto em 48081 coincidiu com o build. Ambos responderam com prontidão e recusaram `GET /api/v1/me` anônimo com 401. Resultados do checkout descrevem o candidato local.
- Referências locais lidas em conjunto com os fontes e testes incluem os READMEs da [raiz](../../README.md), [API](../../backend/README.md) e [interface](../../frontend/README.md), [arquitetura](../ARQUITETURA.md), [identidade](../IDENTIDADE.md), [inventário anterior](../IDENTIDADE-ARQUIVOS.md), [continuidade](../CONTINUIDADE.md), [dependências](../DEPENDENCIAS.md) e [registro histórico](../RELATORIO.md). Os totais antigos nesses documentos correspondem a outras revisões.

## Matriz de requisitos

“Validado” indica o comportamento exercitado neste ambiente. “Parcial” identifica a lacuna para a v1.5. As fases propostas não foram executadas por antecipação.

| Fase | Requisito | Estado e evidência | Trabalho restante |
| --- | --- | --- | --- |
| 0 | Reauditoria, cópia e restauração | Validado localmente, com os dois ensaios abaixo | Aprovação do diagnóstico e do plano |
| 1 | ADRs e contratos | Pendente | Resolver ou adiar expressamente A-01 a A-09, especificar API/Zod, transições, compatibilidade e reversão |
| 2 | Cadastro público e interruptor | Parcial. Apenas fechado ou convite. O fluxo atual exige convite, duas provas, senha confirmada e perfil | Início público com nome, e-mail e senha, verificação obrigatória, sem convite ou confirmação de senha. Aceites conforme A-09 |
| 2 | Verificação e reenvio | Validado no piloto. Prova de uso único, validade, consumo concorrente e repetição idempotente da conclusão | Testar duas inscrições públicas, duplicidade, pendência, destino inválido, reenvios, tentativas e acesso direto à API |
| 2 | Login e credenciais | Validado com usuário legado e e-mail. Argon2id, rehash e rotação presentes | A-01, A-02, A-05, lista local de bloqueio, colisões e jornadas uniformes com medição de tempo |
| 2/6 | Sessões, CSRF e titularidade | Validado localmente. Inatividade, revogação, rotação, SSE e upload cobertos | Preservar as sessões compatíveis. Estender reautenticação aos futuros métodos |
| 3 | Redefinição | Validado para senha local e endereço principal. Resposta genérica e aviso posterior | Conta exclusivamente social, recuperação sem acesso ao provedor e comparação de tempo pendentes |
| 3 | Endereço alternativo | Não iniciado. O modelo atual admite um único e-mail por conta | A-03, verificação separada, recuperação sem login, alertas e proteção do último método |
| 4A | Outbox, worker e captura | Parcial. Transação local, reserva e SMTP operacionais. Dez mensagens recebidas no Mailpit | Contrato comum, profile explícito, bloqueio em produção, templates HTML/texto, testes de renderização |
| 4B | Resend/Brevo e retentativas | Não iniciado. Erros SMTP ambíguos já chegam a `uncertain` | Adaptadores simulados, intenção idempotente, tentativas, classificação, espera e circuito |
| 4C | Webhooks, reconciliação e alertas | Não iniciado | Garantias por provedor, assinatura, tempo, duplicação, transições fora de ordem, métricas agregadas |
| 5 | Google e Microsoft | Parcial. Vínculo explícito e login de vínculo existente. Google exercitado com chaves locais | Validar Microsoft por tenant, callback completo, cadastro social, último método e credenciais autorizadas |
| 5 | GitHub | Não iniciado | Adaptador OAuth próprio, ID estável, endereço primário verificado ou prova adicional |
| 6 | Perfil e conta | Validado para nome, nome de exibição, fuso, mudança de endereço, senha e sessões | Username público, contato alternativo e gerenciamento sem senha local pendem de contrato |
| 6 | Exclusão da conta | Bloqueada por A-04, A-09 e controle E | Não há pedido, prazo, retomada, cancelamento nem registro de exclusões para reaplicar após restore |
| 7 | Interface e acessibilidade | Parcial. Seis telas medidas em seis larguras, teclado e foco cobertos parcialmente | Composição Orion dividida, seis peças reais, compactação móvel, suporte assistivo e captura de exclusão pendente |
| 8–9 | Homologação e lançamento | Bloqueados | Domínio, credenciais, remetente, DNS, revisão jurídica, abuso, alertas, política de retenção, recuperação e aprovação final |

## Rotas e telas

A raiz de API é `/api/v1`. Veja no [inventário](auth-mail-inventory.md#api-do-checkout) os métodos, modelos e status. A camada HTTP usa FastAPI e Pydantic. O cliente tem Axios, Zod e SSE. O contrato atual mistura modelos tipados e respostas dinâmicas. A Fase 1 deve fechar essa diferença antes da mudança de comportamento.

| Fluxo | Caminhos e responsabilidades atuais |
| --- | --- |
| Entrada | `/login` abre `app/Login.tsx`. `GET /auth/options` controla o que aparece. `POST /auth/login` recebe senha e exatamente um de `identifier` ou `username`. A UI pede senha e identificador no mesmo passo. |
| Cadastro | `/register` informa como usar o convite. `/verify` lê o fragmento em `features/auth/proof.ts` e o remove. Só a confirmação chama `POST /auth/challenges/exchange`. `/auth/registration/start` e `/auth/verification/resend` usam a mesma função. `/auth/registration/complete` exige prova e convite pai válidos, versão e request_id. O login é explícito após concluir. |
| Recuperação | `/forgot-password` e o acesso direto a `/reset-password` iniciam o pedido. No fluxo atual, a nova senha aparece após a prova em `/verify`. `POST /auth/password/forgot` devolve 202 genérico. `/auth/password/reset` consome a autorização, revoga sessões e desafios e agenda aviso. |
| Sessão | `GET, DELETE /auth/session`, `POST /auth/reauthenticate`, `GET, DELETE /me/sessions` e `DELETE /me/sessions/{id}`. O cliente `useSession` coordena abas. `/settings/security` liga a `/settings/devices`. A revogação geral exige reautenticação. |
| Perfil | `/settings/account` usa `GET, PATCH /me` com versão e 409 em conflito. `/me/email/start` e `/me/email/complete` verificam a conta e a intenção antes da troca. Havendo endereço anterior, há duas provas. `POST /me/password` rotaciona a sessão atual e revoga as outras. |
| Federação | `Providers.tsx`, `POST /auth/oidc/{name}/start`, `GET /auth/oidc/{name}/callback` e `POST /auth/oidc/complete`. A confirmação volta a `/login`. `GET /me/identities` e `DELETE /me/identities/{id}` administram vínculos. |
| Continuidade | `main.tsx`, `App.tsx` e `Workspace.tsx` conservam o chat. Rotas `/`, `/c/{uuid}`, `/projects/{uuid}`, `/tasks`, `/library`, `/settings` e seções general, account, personalization, security, devices, storage. Sem reconstrução da sidebar. |

## Diagnóstico de segurança e operação

### Conta e autenticação

1. **Compatibilidade de identidade.** A conta principal existente usa política legada e não possui e-mail vinculado. Não inventar endereço nem impor verificação retroativa no login legado. `accounts.id` é UUID. `accounts.username` tem unicidade textual simples. O CLI salva em minúsculas e o login consulta em minúsculas. Não encontrei colisões por caixa na base principal. O cadastro por convite gera `u_` seguido de 32 dígitos hexadecimais aleatórios, independentemente do UUID da conta. A UI oculta esse alias. Não o converter em nome público automaticamente.
2. **Senha.** Em `services/identity/credentials.py`, a política existente para nova senha é 15–256 caracteres após NFC, sem classes obrigatórias, com espaços preservados. A entrada bruta também é limitada. Há 12 itens locais e padrões simples, sem corpus de senhas comprometidas homologado. O limite do formulário deve coincidir com o servidor para Unicode composto e decomposto. `legacy` mantém a comparação exata. Um hash de referência é usado na ausência da conta.
3. **Sessões.** `app/auth.py` e `services/identity/sessions.py` verificam validade, titular, versão de segurança e atividade usando o relógio do banco. Sessão opaca com digest no banco, CSRF de sessão armazenado e comparado, cookie HttpOnly, SameSite Strict e Secure em produção. Padrões de 12 h absolutas, 60 min de inatividade e 5 min para confirmação sensível por finalidade. Sessões antigas podem ter atividade nula. A borda exige Origin permitido nas escritas, aplica CSP, no-store na API, bloqueio de frames e no-referrer. A proteção deve permanecer também no caminho social.
4. **Limites.** Redis mantém contadores com TTL. O login usa 10 solicitações por IP por minuto e desacelera o identificador após cinco falhas. A emissão por destino usa uma por finalidade por minuto, cinco por hora e limite global de 100 por hora nesse caminho. A troca de desafio tem limite por IP. Os limites atuais não equivalem a um orçamento por desafio e conta. O cadastro público precisará de medições sob concorrência, proteção da fila e política para proxy confiável. A resposta em 429 traz 60 s fixos mesmo em janelas distintas.
5. **Provas e privacidade.** `challenges.py` emite segredos aleatórios, conserva digests e usa bloqueio por destino e finalidade. O link inicial é trocado por uma autorização em cookie HttpOnly mais CSRF próprio. Padrões de 48 h no convite, 30 min na verificação e 15 min na recuperação. O grant comum dura até 10 min limitado à validade de origem. A solicitação de recuperação ausente pode gravar uma intenção cancelada sem endereço. O teste compara status e texto. Ainda não comprova uniformidade de latência, tamanho ou estado visual em todos os caminhos.
6. **Conta social.** `accounts.password_hash` é obrigatório. Reautenticação, reset e desvínculo pressupõem senha local. OIDC usa escopo openid, PKCE S256, nonce, emissor fixado, hosts HTTPS permitidos, assinatura RS256, autorização ligada ao navegador no Redis por 300 s e confirmação por 90 s com consumo único. Microsoft exige UUID do tenant. O vínculo é por emissor e sujeito, sem mesclagem pelo e-mail. Ainda não há cache de discovery/JWKS nem indicação separada de homologação do provedor. Hoje a remoção exige senha disponível, impede remover o método da sessão corrente e revoga sessões daquele provedor. Reavaliar todas as sessões e o último método sob bloqueio da conta antes de admitir contas sem senha.
7. **Responsabilidades.** Reaproveitar os serviços existentes. Hoje `api/email.py` importa limites e habilitação de `api/registration.py`. Os handlers de conta e e-mail ainda coordenam transações. Nas fases correspondentes, deixar a leitura de request, cookies e resposta na API. Mover casos de uso, políticas de emissão, verificação, consentimento e gravação de intenção para serviços de domínio compartilhados. Manter transporte externo em infra. No cliente, separar as etapas em `Access.tsx` sem duplicar os componentes de campo, diálogo, sessão ou o estilo Tailwind.

### Correio e worker

`services/identity/challenges.queue` adiciona a intenção na sessão SQLAlchemy do chamador. `worker.py` chama `services/mail_delivery.send_next`, reserva uma linha com SKIP LOCKED, emite a prova e grava `sending` antes da chamada SMTP em thread. O adaptador `infra/mail.py` monta texto simples. O worker grava `accepted` quando o SMTP aceita e `uncertain` em falhas de transporte. A varredura marca envios com mais de três minutos em trânsito como incertos e remove registros mais de 24 h após o vencimento. Os demais estados atuais são `queued`, `expired` e `cancelled`.

- **Risco de duplicação.** Faltam identificação lógica da intenção, tentativas por provedor, identificador remoto, distinção de rejeição definitiva, espera, circuito e reconciliação. O segredo da prova é efêmero. Para compatibilizar retentativa e idempotência, definir antes de codar a reprodução segura do mesmo conteúdo. Sem essa garantia, suspender reenvio ambíguo e exigir reconciliação. Não gravar provas abertas na fila. Não confundir os retries da fila de tarefas com os de correio.
- **Disponibilidade.** O mesmo loop atende tarefas e correio. A espera por SMTP ou por uma tarefa longa pode atrasar a outra fila. Instrumentar idade da intenção e atraso de processamento, falhas agregadas, aceitação, incerteza, bounce e complaint. Evitar expurgar evidência ainda necessária para reconciliação. Nenhuma garantia de entrega final ou leitura.
- **Isolamento.** O Mailpit atual usa sobreposição de Compose, interface em loopback, sem relay configurado, sem volume de caixa, retenção de duas horas e 50 mensagens. A rede mailbox não é marcada como interna. O modo de teste, o convite e o Mock foram rejeitados pela validação de produção. **O validador aceitou o host SMTP mailpit com STARTTLS ligado** e recusou a configuração sem TLS. Ensaio de configuração em memória, sem conexão. Criar barreira explícita para Mailpit e testes de configuração e inicialização antes de homologar 4A.
- **Segredos.** Os parâmetros SQL são ocultados. Em 252 linhas agregadas dos serviços de validação, a busca por marcadores de links de verificação, autorização, CSRF, cookies, senha, callback e endereço sintético não encontrou ocorrência. A busca é limitada aos padrões e à janela consultada. Não há credenciais, códigos, cookies, endereços pessoais ou dumps nas evidências publicadas.

## Evidências e limites

| Verificação nesta execução | Resultado |
| --- | --- |
| Ferramentas | PowerShell 5.1, Python 3.15.3, uv 0.14.0, Ruff 0.17.8, ty 1.5.0, Alembic 1.20.1, Node 26.15.1, npm 12.2.3 |
| Infraestrutura | Docker cliente e servidor 29.10.2, Compose 5.8.1, PostgreSQL 19.0, Redis 8.12.2, Mailpit v1.35.1. Compose principal e sobreposição validados. Volumes pgdata, objects e policy separados por projeto |
| Backend | 110 aprovados, zero falhas ou ignorados, 47,124 s com PostgreSQL e Redis de teste. Ruff, 108 arquivos formatados, ty, uv lock, conferência do ambiente, pip check e Alembic check aprovados |
| Frontend | 12 testes Vitest em cinco arquivos e 24 cenários Playwright em Chromium e Pixel 7 emulado. Zero falhas ou ignorados. Playwright em 54,5 s com um worker. TypeScript, ESLint, Prettier e build passaram. JS inicial 416,18 kB, 132,24 kB gzip |
| Navegador integrado | Aprovado em duas abas com API, sessão, memória, SSE do Mock, navegação, histórico, rascunho, anexos, cancelamento, artefato, exclusão de conversa, fila, resultado e logout |
| Piloto de identidade | Roteiro concluído duas vezes, a segunda com captura. Duas contas sintéticas em validação, dez mensagens na caixa, duas de convite, duas de verificação, duas de recuperação e quatro avisos. Perfil, alteração de senha, dispositivos, armazenamento e novo login passaram |
| Dependências | pip-audit local e npm audit retornaram zero alertas conhecidos. As imagens não foram reavaliadas pelo Scout nesta rodada. [Achados anteriores de sistema e build](../CONTINUIDADE.md#imagens-e-dependências) permanecem abertos para nova análise |
| Não executado | Homologação Google, Microsoft, GitHub, Resend ou Brevo, ensaio de exclusão de conta, medição estatística de enumeração, leitores de tela, axe, Safari, Firefox, aparelhos físicos e carga de produção. Esses itens não contam como testes aprovados |

Os testes de federação exercitam a assinatura local, rejeição de issuer, audience, expiração, nonce, azp e chave inválidos, replay do callback e vínculos explícitos com respostas simuladas. Não há ensaio completo com tenant Microsoft, provedor real ou GitHub. A prova SMTP é de captura local. Nenhum envio externo, chamada paga à OpenAI, uso de credencial de provedor, alteração de DNS ou contratação foi feito. A pesquisa pública e a consulta a registros de dependências foram independentes das integrações do produto.

### Argon2id local

Oito pares sequenciais de hash e verificação para cada comprimento com entradas sintéticas e Unicode, no Python do Windows. Custo de memória de 65.536 KiB por cálculo, três iterações e paralelismo quatro. O semáforo no processo admite três cálculos concorrentes, cerca de 192 MiB apenas de memória de trabalho nesse limite. Não reduzir o custo com base nesta amostra.

| Caracteres | Hash mediano / máximo em ms | Verificação mediana / máxima em ms |
| ---: | ---: | ---: |
| 15 | 83,8 / 130,0 | 72,7 / 122,3 |
| 64 | 62,9 / 86,0 | 62,6 / 127,8 |
| 256 | 62,7 / 106,0 | 67,0 / 140,9 |

Os valores confirmam o processamento de 256 caracteres nesta máquina. A variação não estabelece vantagem de nenhum comprimento. Antes de produção, medir contenção, p95 e memória no runtime final.

### Capturas

Piloto real isolado, Chromium, dados fictícios, movimento reduzido, tema escuro, endereço mascarado. Foram 36 capturas, com 320, 360, 390, 768, 1.024 e 1.440 px de largura. Sem excesso de largura no documento ou no diálogo medido. Em 320 px, o link de retorno do cadastro fica parcialmente abaixo da área visível no primeiro quadro e requer rolagem vertical. A tela de exclusão pendente ainda não existe. O conjunto completo privado fica em `.tools/orion-f0-323e1b-images`. Abaixo está a amostra versionada.

| Estado | Celular | Desktop |
| --- | --- | --- |
| Login | [390 px](auth-mail/login-390.png) | [1.440 px](auth-mail/login-1440.png) |
| Verificação | [390 px](auth-mail/verify-390.png) | [1.440 px](auth-mail/verify-1440.png) |
| Conclusão do cadastro | [390 px](auth-mail/register-390.png) | [1.440 px](auth-mail/register-1440.png) |
| Recuperação | [390 px](auth-mail/forgot-390.png) | [1.440 px](auth-mail/forgot-1440.png) |
| Conta | [390 px](auth-mail/account-390.png) | [1.440 px](auth-mail/account-1440.png) |
| Segurança e login | [390 px](auth-mail/security-390.png) | [1.440 px](auth-mail/security-1440.png) |

## Backup e restauração

O host tinha cerca de 399 GiB disponíveis no disco C. A VM informou 948 GiB livres no volume virtual. Considerar o limite físico inferior. A base principal tinha cerca de 9,2 MiB e nenhuma execução ou tarefa ativa na inspeção. As leituras e a restauração usaram `ops/backup.py`, com lock de publicação de objetos, snapshot PostgreSQL, catálogo do dump, manifesto, SHA-256 e criação de bancos novos em `ia-validation`. Sem API ou worker ligados às bases restauradas.

| Origem | Snapshot privado em .tools/backup | Destino isolado | Resultado |
| --- | --- | --- | --- |
| Principal | `snapshot-20261227-182311-4a4a5aa9` | `ia_recovery_a2c09f2508ff` | 18 tabelas, 67 linhas, nenhum objeto referenciado |
| Piloto | `snapshot-20261227-182722-b14e1134` | `ia_recovery_8d383ad21287` | 18 tabelas, 254 linhas, cinco objetos conferidos |

Em ambos, a revisão restaurada foi 0007. Todas as contagens e somas por tabela coincidiram com a leitura anterior ao snapshot. Zero restrições pendentes de validação. O segundo ensaio cobre a restauração dos bytes que não existiam na base principal. As cópias contêm dados privados e devem ficar restritas inclusive no banco de validação. O script não cifra o backup nem inclui segredos, volume de políticas, órfãos ou dados apenas remotos. Nenhuma cópia foi promovida. Nova cópia e ensaio são obrigatórios antes de migrar.

Após os testes, API, worker e Mailpit de validação foram parados. PostgreSQL e Redis de validação voltaram a ser os únicos serviços ativos do projeto isolado. Os quatro serviços principais continuaram saudáveis. O rollback da Fase 0 não requer restauração, downgrade ou mudança da aplicação.

## Plano de migração e aceite incremental

**Base real em 0007.** 0001 estrutura a plataforma, 0002 introduz memória, 0003 amplia continuidade, 0004 registra remoção, 0005 adiciona identidade e perfis, 0006 provas, outbox e aceites, 0007 identidades externas. As revisões 0005 a 0007 recusam downgrade. Reconfirmar o head antes de numerar qualquer revisão. Não criar tabelas conceituais em duplicidade. Nenhuma migração autorizada no volume principal.

| Sequência | Proposta sujeita à aprovação | Critério de saída e reversão |
| --- | --- | --- |
| 1 | ADRs de identidade, email-first, senha, recuperação, federação, estados de correio, exclusão e privacidade. Mapear entrada, saída, erros, versões, idempotência, expiração e autorização por endpoint, com contratos Zod e compatibilidade legada | A-01 a A-09 resolvidas ou adiadas, sem efeitos em runtime. Revisar documentos antes de publicar o novo contrato |
| 2 | Acrescentar estado pendente com endereço normalizado, nome, versão da política, verificador de senha protegido, prazo e chave de intenção. Vincular prova à tentativa específica. Persistir a conta e os aceites após posse confirmada. Introduzir alias novo com índice único por chave normalizada, preservando o login antigo | Não aceitar ativação com dados arbitrários pré-preenchidos por terceiro. Ensaiar concorrência, repetição, expiração, login antigo e convite histórico. Manter o interruptor de emergência e fechar novas inscrições ao recuar |
| 3 | Como a PK de account_emails é account_id, avaliar uma associação separada de recuperação, opcional, com FK, verificação e versão. Manter o principal como único endereço de login. Vínculo e substituição por reautenticação e prova | Testar alteração concorrente, alertas, remoção do último método, endereço arbitrário, reset e revogação. Desativar a nova finalidade sem perder vínculos |
| 4A | Preservar a outbox e o worker. Introduzir `MailService.enqueue` na transação do caso de uso, versão de template, finalidade, expiração e intenção única. Integrar o contrato mínimo com a Fase 2 antes da aceitação ponta a ponta. Validar os 13 templates da seção 5.7 em HTML e texto no Mailpit | Preservar a leitura de linhas antigas e não reenfileirar aceitas. Em recuo, suspender os novos envios e preservar pendências |
| 4B–4C | Acrescentar tentativas por provedor, lease, status, próxima execução, ID externo, categoria de erro, latência e eventos deduplicados. Simular Resend/Brevo por HTTP e SMTP local. Usar 429 com espera, 401/403 com alerta, falha permanente sem retry e incerteza sem fallback | Testar falha após aceitação, replay e eventos fora de ordem. Exigir verificação de origem compatível com cada fornecedor. Pausar o dispatcher afetado e reconciliar antes de retomar |
| 5 | Resolver a obrigatoriedade de password_hash antes de admitir conta exclusivamente social. Preparar representação aditiva para credencial opcional, leitores compatíveis e proteção transacional do último método. Google e Microsoft primeiro, GitHub OAuth separado | Sem senha fictícia ou merge de e-mail. Cobrir último método concorrente, claims, tenant, callback, PKCE e endereço indisponível. Recuar sem deixar contas sociais sem acesso |
| 6 | Pedido de exclusão separado e configurável, reautenticação, confirmação, bloqueio, revogação, cancelamento e etapas retomáveis. O CHECK atual só aceita active ou disabled. Tratar referências compartilhadas e FKs RESTRICT. Registro de exclusões preservado fora da janela do snapshot | Simular falha intermediária, reexecução, streams, uploads, tarefas e restore com reaplicação de exclusões. Pausar antes da remoção definitiva. Nunca reativar dados apagados por restauração automática |
| 7 | Reaproveitar Login, Access, Fields, Providers e tokens em styles.css. Composição dividida no desktop e formulário integral no celular. Seis referências possíveis com dados sintéticos são histórico, projetos, memória, biblioteca, anexos e tarefas | Regressão completa, seis larguras, foco, teclado, contraste, movimento reduzido, leitores e evidências sem segredos. Manter a tela anterior compatível até aceite |
| 8–9 | Somente após autorizações específicas, homologar callbacks HTTPS, tenant, credenciais, domínio, remetente, SPF, DKIM, DMARC, limites, custos, eventos e monitoramento. Finalizar revisão jurídica e controles de abuso | Sem abertura pública por efeito da configuração de desenvolvimento. Suspender cadastro, provedor e consumidor afetados se houver divergência. Reconciliar e obter aprovação antes da retomada |

Em cada fase com banco, gerar backup novo, restaurar em destino isolado, medir contagens, restrições, identificadores, sessões, perfis, hashes de conteúdo e referências. Ensaiar o upgrade em cópia e a volta do binário compatível com o esquema aditivo. Validar Alembic, API e navegador. Em caso de divergência, parar a promoção, manter o volume original e usar revisão corretiva. Antes de qualquer retorno de backup, reconciliar mudanças posteriores, revogações e exclusões, bloquear filas antigas e invalidar provas e sessões restauradas. Não usar reset, remoção de volumes ou downgrade destrutivo.

## Decisões do proprietário

As recomendações abaixo estão em revisão. A aprovação do diagnóstico libera a redação de contratos da Fase 1. A autorização para a fase seguinte depende de decisões aprovadas ou explicitamente adiadas. Nenhum aceite técnico equivale a autorizar operação comercial, migração principal, envio real, exclusão definitiva ou despesa.

| ID | Recomendação para deliberação |
| --- | --- |
| A-01 | Manter 15 a 256 caracteres para senha nova, sem classes obrigatórias, com NFC, espaços significativos, Argon2id, rehash e lista local de senhas comuns e comprometidas. Preservar legadas |
| A-02 | Primeiro passo de e-mail ou usuário. Próxima tela de senha idêntica para todos, com recuperação e cadastro explícito. Sem consulta pública de existência |
| A-03 | Permitir um e-mail alternativo opcional verificado, exclusivo para recuperação, com reautenticação e alertas. Nunca torná-lo login automaticamente |
| A-04 | Adiar prazo e exclusão definitiva até definir cancelamento, retenção e revisão jurídica. Sete dias continuam uma opção |
| A-05 | Proposta inicial de 3 a 30 caracteres ASCII minúsculos, dígitos, ponto, hífen e sublinhado, início e fim alfanuméricos. Reservar nomes do sistema e prefixo u_, impedir ambiguidades com login antigo. Mudança após confirmação e reautenticação, intervalo sugerido de 30 dias. Mostrar inicialmente no perfil do titular sem diretório público |
| A-06 | Manter MFA, passkeys e SMS fora da primeira entrega. Planejar TOTP e códigos de recuperação posteriormente |
| A-07 | Mailpit local e adaptadores Resend/Brevo simulados. Adiar escolha de fornecedor externo, contratação e credenciais |
| A-08 | Google/Microsoft OIDC e GitHub OAuth somente em simulações, escopos mínimos. Adiar homologação e qualquer uso de credenciais reais |
| A-09 | Manter textos do piloto limitados a testes. Adiar publicação até definir responsável, canal do titular, finalidades, bases legais, retenção, descarte, backups, subprocessadores, transferências, incidentes e revisão de termos e privacidade |

## Fontes externas conferidas

- A orientação de senha para fator único contempla mínimo de 15 caracteres, ausência de regras obrigatórias de composição e comparação com lista de bloqueio. O teto de 256 é uma decisão do produto. [NIST SP 800-63B-4, seção 3.1.1](https://pages.nist.gov/800-63-4/sp800-63b.html#passwords).
- A neutralidade na recuperação envolve tanto a mensagem quanto o tempo de resposta. [OWASP Forgot Password Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html#forgot-password-request).
- Para o fluxo web de OAuth Apps no GitHub.com, a documentação prevê PKCE S256 e code_verifier. A confirmação documental resolve R-06 para esse tipo de aplicação. Falta o teste do adaptador. [GitHub OAuth Apps](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/authorizing-oauth-apps#web-application-flow).
- A janela de retenção documentada para a chave de idempotência do Resend é de 24 horas. Não aplicar essa garantia à Brevo por analogia. Tratar eventos de entrega e aceitação como etapas distintas. [Resend](https://resend.com/docs/dashboard/emails/idempotency-keys) e [eventos transacionais da Brevo](https://developers.brevo.com/docs/transactional-webhooks).
- A configuração da captura foi confrontada com as opções públicas de relay do Mailpit. A comprovação do piloto se limita ao ambiente local. [Mailpit](https://mailpit.axllent.org/docs/configuration/runtime-options/#smtp-relay).
