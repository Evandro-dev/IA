# Identidade, acesso e navegação

Etapa aprovada em 26/12/2026 · aceite local em 27/12/2026. O plano de referência é o caderno da Fase 0 em `Downloads/IA-Fase-0-2026-12-26`. O [acompanhamento anterior](CONTINUIDADE.md) permanece como registro da continuidade técnica. O [inventário desta etapa](IDENTIDADE-ARQUIVOS.md) compara os fontes com a cópia local de antes da implementação.

## Revisão das configurações

A revisão de 27/12/2026 separou os formulários de conta, e-mail, senha e dispositivos. A navegação móvel fica sob **Configurações**. A tela **Geral** e o seletor do chat compartilham o modo salvo. Ao falhar a gravação, a interface restaura a seleção anterior e informa o erro. O idioma continua em português.

Em **Conta**, o lápis abre a edição com foco no campo escolhido. Um conflito de versão bloqueia o próximo envio até a revisão. O login legado é somente leitura. **Segurança e login** leva a sessões ativas. **Dispositivos** apresenta o método, a atividade, o prazo por inatividade quando aplicável e o limite absoluto. **Cancelar** recebe foco nas confirmações de revogação e exclusão.

**Armazenamento** soma bytes únicos do titular, incluindo os que aguardam limpeza. Arquivos e Imagens indicam quantidades físicas e vínculos separadamente. O resumo abrange todas as páginas. A Biblioteca preserva o destino contextual. Um temporário vencido fica inacessível até a limpeza. A expiração da cópia remota não invalida o original local. Uma sessão revogada durante a leitura do upload não autoriza a publicação do arquivo.

Referências visuais usadas apenas na apresentação. Uso e análises, histórico de segurança e preferências de notificações locais ficaram para avaliação posterior. Nenhum dado pessoal das referências foi cadastrado.

## Acompanhamento

| Fase e seções do pedido | Entrega | Estado e evidência |
| --- | --- | --- |
| F0 · 1–4, 30–33 | Auditoria, pesquisa independente, decisões e desenhos | Validado e aprovado. Referências e hipóteses no caderno original. |
| F1 · 4–6, 8–10 | Revisão 0005, UUID, credencial, sessão, CSRF | Validado localmente com conta e administrador sintéticos, senha exata e ensaio com dados antigos. |
| F2 · 5–8, 12 | Revisão 0006, convites, cadastro, confirmação de e-mail e recuperação | Validado no piloto isolado com Mailpit. Cadastro público fechado. |
| F3 · 9–12, 23 | Perfil, senha, endereços, dispositivos, preferências | Validado em API e navegador. Testes de concorrência, troca de e-mail e revogação. |
| F4 · 13, 25 | Roteador, links diretos e chat persistente | Validado com histórico, envio em curso, alternância de áreas e duas abas. |
| F5 · 14–22, 26 | Sidebar, busca, projetos, histórico, menus, temas e atalhos | Validado em Chromium desktop e emulação móvel. Telas entre 320 e 1.440 px. |
| F6 · 23–24 | Tarefas, Biblioteca, Armazenamento e Memória | Validado com fila, anexos locais, conflito de versão, filtros e artefato. |
| F7 · 7, 11, 27–28 | Revisão 0007 e vínculos Google e Microsoft | Implementado e testado com respostas controladas e assinaturas locais. Homologação externa bloqueada por credenciais e autorização. |
| F8 · 29–32 | Integração, preservação, medição, segurança e documentação | Aceite de desenvolvimento local. Ver evidências e limites abaixo. |

As fases 1–6 têm validação dos comportamentos descritos. A homologação pública, a revisão jurídica e os testes em navegadores e aparelhos adicionais continuam pendentes. MFA, passkeys, cadastro social direto, compartilhamento, pagamentos, plugins e automações ficam fora desta entrega. Os recursos musicais continuam removidos.

## Uso local

- Entre em [localhost:8000](http://localhost:8000) com usuário e senha da instalação. Quem já tem conta pode continuar sem perfil nem endereço verificado. **Mock local** identifica as respostas simuladas. O Compose padrão mantém cadastro, correio e login social desligados.
- Abra **Novo chat** ou escolha **Projetos → nome do projeto → Novo chat aqui**. A primeira confirmação do servidor produz `/c/{uuid}`. O UUID identifica a conversa. Cada operação verifica o titular no servidor.
- Pesquise por título ou mensagem com **Ctrl+K** ou **⌘K**. Filtre por projeto, ativas ou arquivadas. Use as setas e Enter. Escape fecha primeiro o submenu e devolve o foco ao controle anterior. O menu da conversa inclui renomear, fixar, mover, arquivar e excluir com confirmação.
- As áreas administrativas deixam o chat montado. **Voltar ao chat** retorna ao destino em andamento. A troca de conversa pede confirmação durante o envio. Os rascunhos de texto ficam na memória da aba por conversa ou projeto. Logout e recarga limpam os rascunhos. A seleção de arquivos fica no navegador até o envio. Trocar de conversa limpa a seleção.
- Em **Tarefas**, escolha o projeto ou a visão geral. Em **Biblioteca**, confira o destino antes de reutilizar um arquivo. **Configurações → Armazenamento** mostra a cota e as pendências. Permanecem os limites configuráveis de 2 GiB por usuário, 10 GiB globais, reserva de disco e 24 horas para temporários sem vínculo.
- Use o ícone de memória no chat, o detalhe do projeto ou **Configurações → Personalização**. Uma edição desatualizada recebe 409. A tela mostra a versão atual junto ao texto em edição e pede uma escolha antes do próximo envio.
- O menu de perfil mostra **Configurações** e **Sair**. As seções disponíveis são Geral, Conta, Personalização, Segurança, Dispositivos e Armazenamento. A aparência salva tema, largura e abertura de grupos sob `ia:ui:v1:{uuid}` no navegador. O modo de resposta fica no servidor.

## Piloto opcional por convite

Para exercitar o cadastro com dados fictícios, use o projeto Docker isolado. O Mailpit local recebe mensagens SMTP reais do worker e as mantém temporariamente em memória. Não há envio para o endereço externo. Qualquer pessoa com acesso à caixa local pode ler os links. Não use endereços ou senhas reais. Acesse o piloto somente pelo host e porta indicados.

Na raiz do projeto em PowerShell, com Docker Desktop disponível, execute a preparação de segredos de teste apenas em uma instalação nova. Preserve os segredos e volumes já existentes.

```powershell
# Somente se ainda não houver segredos de validação
py ops/provision.py --test
```

```powershell
$env:IA_PILOT_ORIGIN = 'http://127.0.0.1:48081'
$compose = @('compose','--env-file','backend/.env.example','-p','ia-validation','-f','compose.yaml','-f','ops/compose.test.yaml','-f','ops/compose.mailpit.yaml')
docker @compose up -d --build --wait --wait-timeout 180
docker @compose exec api python -m app.invite
```

1. Informe um endereço sintético, por exemplo `pessoa@example.org`. Use um endereço novo para cada cadastro.
2. Abra a [caixa do piloto](http://127.0.0.1:48025). Siga o convite no mesmo perfil de navegador, confirme a ação e informe o endereço convidado. Abra o segundo e-mail e confirme o endereço.
3. Defina e confirme a senha, preencha nome e fuso e confira os dois textos de teste. Após concluir, entre em [127.0.0.1:48081](http://127.0.0.1:48081). O primeiro acesso exige login explícito.
4. Para recuperar o acesso, saia, use **Esqueci minha senha** e abra o link recebido na caixa do piloto. Para trocar o e-mail, confirme o endereço anterior e depois o destino solicitado usando a conta original.
5. Para suspender o piloto, execute `docker @compose stop --timeout 100`. O armazenamento de validação fica preservado. A caixa é volátil.

O teste automatizado equivalente é `node e2e/pilot.ts` dentro de `frontend` com o piloto em execução. O teste cria uma conta fictícia no projeto de validação. Não altera a instalação principal.

## Contratos

Caminhos relativos a `/api/v1`. A especificação gerada em desenvolvimento fica em `/openapi.json`. Escritas exigem origem permitida. Operações autenticadas usam o cabeçalho `X-CSRF-Token`. Respostas de erro expõem `code` e `message` e não incluem a entrada privada.

| Caminho e método | Comportamento |
| --- | --- |
| GET /auth/options | Informa modo de registro, recuperação, provedores configurados e documentos do piloto. |
| POST /auth/login | Recebe `identifier` ou o campo legado `username`, e `password`. Devolve identidade, método, validade e CSRF. Sessão em cookie HttpOnly. |
| GET e DELETE /auth/session | Recupera identidade ou encerra a sessão. Leitura periódica sem atividade não renova a inatividade. |
| POST /auth/reauthenticate | Senha atual e finalidade `sessions`, `email` ou `identity`. Rotaciona cookie e CSRF. |
| POST /auth/challenges/exchange | Troca `purpose` e `token` por autorização curta em cookie e CSRF próprio. O GET do link não consome a prova. |
| POST /auth/registration/start e /auth/verification/resend | Requer prova de convite e e-mail correspondente. Resposta genérica 202. |
| POST /auth/registration/complete | Requer prova de endereço, perfil, senha e confirmação, aceites, versão e `request_id`. Conclusão transacional e repetição idempotente da mesma solicitação. |
| POST /auth/password/forgot e /auth/password/reset | Solicitação genérica e redefinição com prova. Revoga sessões e provas anteriores. |
| GET e PATCH /me | Perfil privado com estado da conta e endereço verificado. A edição recebe `version` e devolve 409 em conflito. A versão inicial de perfil ausente é zero. |
| POST /me/email/start e /me/email/complete | Reautenticação e confirmações vinculadas à conta, versão e destino. `proof_csrf` representa a prova adicional. Trocar o e-mail encerra as sessões. |
| POST /me/password | Confirma a senha atual, rotaciona a sessão atual e revoga as demais. |
| GET e DELETE /me/sessions, DELETE /me/sessions/{id} | Lista, encerra todas após reautenticação ou revoga uma sessão do titular. |
| GET /me/identities e DELETE /me/identities/{id} | Lista métodos ou desvincula após reautenticação. Preserva acesso local. |
| POST /auth/oidc/{name}/start, GET /auth/oidc/{name}/callback, POST /auth/oidc/complete | Inicia login ou vínculo, verifica o retorno do navegador e exige confirmação. |
| GET e PUT /settings | Lê e mescla o modo de resposta sem apagar preferências anteriores. |
| GET /files/storage/usage | `offset` e `category` opcional, com valores `files` e `images`. `used`, `limit`, `pending` e `categories` valem para a conta. `files` e `has_more` tratam a página filtrada de até 50 vínculos. |
| GET /projects/{id} | Recupera detalhe com autorização, inclusive fora da primeira página. |
| GET /conversations | Busca por título ou conteúdo. Filtros `q`, `state`, `project_id` e paginação por cursor. |
| GET /memory/entries, PUT e DELETE /memory/{key} | Escopo global, projeto ou conversa. Escrita condicionada à versão. |

O servidor entrega a SPA em `/`, `/c/{uuid}`, `/projects/{uuid}`, `/tasks`, `/library`, `/settings`, `/settings/{section}`, `/login`, `/register`, `/verify`, `/forgot-password` e `/reset-password`. O fluxo real de confirmação lê o fragmento de `/verify` e o remove da barra de endereço. O proxy deve preservar os erros de API e assets e omitir parâmetros de callback, cookies e corpos privados dos logs.

## Segurança e configuração

- **Dados legados.** A revisão 0005 mantém o UUID, username, hash, administrador, preferências, titularidade e prazo das sessões anteriores. Não inventa perfil nem endereço. As novas tabelas de perfil e endereço usam o UUID original. O estado da conta e a revisão de segurança condicionam o acesso.
- **Credenciais.** Novas senhas usam NFC, de 15 a 256 caracteres e espaços significativos. A entrada bruta também é limitada a 256. A política legada preserva a comparação exata. O hash Argon2id é atualizado após autenticação válida se os parâmetros mudarem. O trabalho de hash é limitado a três execuções concorrentes por processo. A lista de senhas comuns é local e pequena, complementada por padrões triviais. Antes de abertura pública, homologar um conjunto mais amplo e a estratégia de atualização.
- **Sessões.** `SESSION_HOURS=12`, `SESSION_IDLE_MINUTES=60` e `REAUTH_MINUTES=5` são os padrões. O cookie é HttpOnly e SameSite Strict com Secure em produção. O servidor salva o digest do identificador. A interface sinaliza atividade, sincroniza abas e trata expiração. O stream revalida a sessão durante a emissão e antes de concluir.
- **Provas.** A revisão 0006 cria desafios, fila de entrega e aceites versionados. Por padrão, o convite expira em 48 h, a verificação em 30 min, a recuperação em 15 min e a autorização seguinte em até 10 min. A autorização inicial do convite pode durar até 40 min. A expiração da prova de origem prevalece. Tokens brutos ficam fora da fila e das tabelas. A troca é atômica e a emissão de substitutos é serializada por destino e finalidade.
- **E-mail.** O domínio é convertido para ASCII e a chave de comparação usa minúsculas, preservando pontos e sufixos. Endereços com parte local internacionalizada não são suportados. A alteração de um endereço verificado exige acesso à caixa antiga e à nova. O servidor vincula a intenção ao destino proposto antes da primeira prova.
- **Operação do correio.** O worker reserva a entrega no PostgreSQL. `accepted` significa que o SMTP aceitou a mensagem. `uncertain` exige conferência e novo pedido controlado. Os demais estados são `queued`, `sending`, `expired` e `cancelled`. Provas e registros de envio podem ser removidos após 24 h do vencimento. Limites no Redis protegem login, reautenticação, emissão e recuperação. Evite registrar endereços ou conteúdo. Para inspecionar falhas, use contagens agregadas por estado e categoria.
- **Configuração.** Os padrões são `REGISTRATION_MODE=closed` e `MAIL_BACKEND=disabled`. A sobreposição de teste fornece SMTP privado. O modo `test` de correio exige ambiente de teste. O piloto por convite é recusado em produção. Fora do Compose, configure apenas o arquivo do backend ou segredos de runtime. O parâmetro `--env-file` do Compose serve à interpolação e não injeta automaticamente valores no container.
- **Federação.** A revisão 0007 garante unicidade por emissor e sujeito, e por conta e provedor. O vínculo exige sessão da conta original e reautenticação. Nenhum e-mail de terceiros cria ou mescla contas. A integração usa código de autorização, PKCE S256, nonce, estado de uso único no Redis e assinatura verificada. A transação inicia com 300 s e a confirmação final com 90 s. Microsoft exige um tenant UUID explícito. Para homologar, definir `PUBLIC_ORIGIN` HTTPS autorizada, redirecionamento exato para o callback, `GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_SECRET` ou `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET` e `MICROSOFT_TENANT`. Manter segredos fora do cliente, repositório e logs. Nenhuma dessas credenciais foi configurada nesta entrega.

## Evidências de validação

Resultados locais de 27/12/2026. O ambiente de integração utilizou o projeto `ia-validation`, base `ia_test` para testes Python e usuários sintéticos. A instalação principal não recebeu contas nem mensagens de teste.

| Verificação | Resultado |
| --- | --- |
| Backend | 107 testes aprovados com integração ativa. Ruff, formatação, ty, uv lock, uv sync em modo de conferência, pip check e Alembic sem divergência. |
| Interface | 12 testes Vitest e 20 cenários Playwright aprovados em Chromium desktop e Pixel 7 emulado. Typecheck, ESLint, Prettier e build aprovados. |
| Navegador com API e fila | Fluxo de duas abas com login, memória, streaming durante navegação, upload, cancelamento, URLs, artefato, exclusão, aprovação da tarefa, resultado e logout. |
| Identidade | Convite, segundo e-mail, criação, alteração de perfil, recuperação e novo login via Mailpit. Cobertura de confirmação de endereço antigo e novo, troca de destino recusada, revogação durante SSE, expiração, reuso, simultaneidade e falha SMTP nos testes de API. |
| Compatibilidade | Ensaio 0002 → 0004 → 0007 com dados de controle. Conferidos UUIDs, perfis ausentes, usuário, administrador, hash, preferências, sessão, prazo, vínculos, mensagem, memória e referência remota antiga. |
| Recuperação | Reinício isolado de PostgreSQL, Redis, worker e API. Conferidos sessão, conversa arquivada e fixada, mensagens e bytes do artefato. Backup e restauração de banco e cinco objetos em destino novo. |
| Segurança | Auditorias de dependências sem alertas conhecidos. Login OIDC testado com simulações de metadados e retorno, validação local de assinatura e claims, PKCE, vínculo e desvínculo. |
| Acessibilidade | Teclado, foco, Escape em submenu, retorno ao acionador, modais, busca, controle de tema, largura e layout móvel. Inspeção visual com dados fictícios em modo claro e escuro. Sem certificação de acessibilidade. |

O teste de troca rápida entre Tarefas e Novo chat detectou uma corrida de navegação. A sincronização passou para a mudança de rota aceita e o teste passou quatro vezes consecutivas antes da suíte final. A tela de conflito de memória foi exercitada com um 409 controlado. O teste de revogação SSE passou após corrigir a entrada da primeira mensagem no próprio teste para `FirstTurn`.

### Medição local anterior à revisão das configurações

`ops/check_load.py` executa `ops/sample_asgi.py` dentro de duas imagens locais na rede de validação, com bases novas e armazenamento temporário. Antes de atualizar a imagem principal, a versão original veio de `ia-api` e a candidata de `ia-validation-api`. Após a atualização, use `--baseline` com o digest completo de uma imagem antiga local confiável. O runner recebe acesso somente aos segredos de validação necessários à conexão. O teste usa ASGI em processo, com Mock, sem TLS, navegador ou rede externa. O primeiro ensaio esbarrou na reserva de 512 MiB em volume temporário de 64 MiB. Repetimos com teto temporário de 600 MiB, preservando as cotas do produto.

Três clientes fizeram sete rodadas simultâneas de login. Depois, dez rodadas combinaram histórico de duas entradas, upload de texto de 32 KiB e geração SSE até o evento final. Percentil 95 em milissegundos, com limite de 1,5 CPU e 768 MiB por processo de teste.

| Métrica | Antes | Candidata |
| --- | ---: | ---: |
| Login, 21 amostras | 1.423 | 1.626 |
| Histórico, 10 amostras | 89 | 76 |
| Upload, 10 amostras | 162 | 135 |
| SSE completo, 10 amostras | 449 | 392 |
| Pico de RSS em KiB | 330.048 | 349.664 |
| CPU de processo em segundos | 12,60 | 13,39 |

O login teve p95 cerca de 203 ms maior na amostra de três verificações concorrentes. O pico de RSS subiu cerca de 19 MiB. São amostras pequenas em hardware compartilhado. Repetir sob carga representativa antes de dimensionar a instalação. Não reduzir o custo de senha com base nesta medição. O pacote JS principal ficou em 415,44 kB minificado e 132,03 kB com gzip no build local. Roteador, menus, histórico e PDF têm chunks separados.

### Reproduzir os testes

Siga a [preparação da API](../backend/README.md) e da [interface](../frontend/README.md). Execute os lotes pesados em sequência. Não reinicie o banco de validação durante outro teste. Na raiz, com a infraestrutura de validação ativa, use os comandos abaixo.

```powershell
python ops/check_migrations.py
python ops/check_stack.py --sample
python ops/backup.py --test
```

O teste de migração e as restaurações criam bancos exclusivos. O teste de persistência reinicia apenas serviços do projeto `ia-validation`. Para o teste integrado com navegador, compile a interface e execute `python -m tests.browser` na pasta backend com o ambiente de testes isolado. Execute o piloto conforme a seção própria. Os testes não exigem chave nem créditos OpenAI.

## Atualização local e recuperação

A instalação principal passou de 0004 a 0007. A verificação anterior encontrou uma conta, seis tarefas encerradas, nenhuma execução em curso e nenhum chat ou objeto vinculado. A auditoria indicava quatro conversas excluídas depois da cópia inicial. A atualização manteve essa situação e não restaurou as exclusões. Os dados das colunas anteriores de contas e sessões, projetos, conversas, mensagens, memórias, resumos, recursos, execuções, tarefas e auditoria foram comparados antes e depois, sem divergências. Os containers de PostgreSQL e Redis e os volumes anteriores permaneceram em uso. A verificação final conferiu saúde, revisão, Mock, rotas diretas e recusa de acesso anônimo. Não foi usada senha de conta real.

Backups privados fora do Git em `.tools/backup`. A cópia inicial `snapshot-20261227-020831-617b9d36` tem dois objetos anteriores às exclusões. As cópias imediatamente antes e depois da atualização foram `snapshot-20261227-132937-565212e9` e `snapshot-20261227-133037-824c7146`, ambas sem objetos vinculados. Houve ensaio de restauração em destinos exclusivos. Os serviços de validação e o Mailpit ficaram parados no final para economizar memória. Proteja também as bases de recuperação e cópias locais. O material anterior não foi descartado.

Para uma nova atualização, confira o destino e as operações em curso, gere o backup conjunto e ensaie a recuperação em base nova com worker e envio de correio desligados. Interrompa a promoção em caso de divergência de identidade, referência ausente, exposição de prova ou falha de autorização. Os esquemas de identidade são aditivos e não autorizam downgrade destrutivo. Em incidentes, mantenha o acesso local compatível, feche o piloto e desabilite o provedor afetado. Antes de promover uma cópia, reconcilie alterações e exclusões posteriores, invalide sessões e provas restauradas e bloqueie o reenvio de filas anteriores. Veja [backup e recuperação](ARQUITETURA.md#backup-e-recuperação).

Faltam homologação real de Google e Microsoft, SMTP externo, revisão dos textos para uso público, testes em Safari, Firefox, aparelhos físicos e leitores de tela. Nenhuma chamada paga à OpenAI foi realizada.
