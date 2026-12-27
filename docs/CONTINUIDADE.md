# Continuidade técnica · 26/12/2026

Para a etapa posterior, consulte [identidade e navegação em 27/12/2026](IDENTIDADE.md). O registro abaixo descreve a base anterior à revisão 0005.

Referência do levantamento em main `ec3ad3c15bf58474d53d576276467de3633783e2` e alterações locais sobre esse commit. A auditoria encontrou 13 modificações, 407 exclusões e 126 arquivos novos. As cinco auditorias de texto existentes foram consultadas. Os 21 blocos da auditoria de memória detalhada coincidiram com as fontes na inspeção inicial. O relatório de integração separado e o AGENTS.md estavam ausentes.

## Ordem e dependências

1. Verificar correções, isolar dados sintéticos, medir consumo, conferir a versão histórica e validar a base 0002.
2. Migrar contratos e índices de forma aditiva. Provar atomicidade do envio e isolamento antes de conectar navegação, busca e histórico.
3. Exercitar o provedor simulado no mesmo fluxo de geração, recuperar contexto local, aplicar escopos, resumir, limitar e invalidar.
4. Integrar navegação, histórico, busca, gerenciamento, memória e rascunhos à interface existente.
5. Consolidar limpeza e worker, armazenamento condicionado à política, anexos e prévia.
6. Validar migrations, navegadores, falhas, auditoria e Docker. Atualizar evidências, decisões e limites.

## Acompanhamento

| Seção | Estado | Evidência ou dependência |
| --- | --- | --- |
| 1. Contextualização | Validado | 34 seções lidas integralmente e complemento do usuário incorporado. |
| 2. Diretrizes gerais | Validado | Fontes locais copiadas antes das mudanças. Diretivas de preservação mantidas. |
| 3. Virtualização e Docker | Validado | Engine Linux, Compose, API, worker, PostgreSQL e Redis saudáveis. Migration com saída 0. |
| 4. Correção do contexto de build Docker | Validado | Lista permitida no .dockerignore e builds concluídos com npm ci. |
| 5. Atualização de dependências | Validado | Locks preservados, versões conferidas e duas bibliotecas de prévia adicionadas. |
| 6. Auditoria de vulnerabilidades Docker | Validado | Sete inventários SPDX e varreduras com e sem filtro de correção. Achados abaixo. |
| 7. Vulnerabilidades do runtime Python | Validado | Sem pip, ensurepip ou setuptools no runtime. API, migrate e worker sem correção disponível no Scout. |
| 8. Vulnerabilidades internas do npm | Bloqueado | Achados no npm embarcado no Node de build. Sem versão oficial nova verificada que os resolva. Fork fora da aplicação. |
| 9. Vulnerabilidades do PostgreSQL e Gosu | Bloqueado | Gosu 1.20 da imagem oficial ainda tem achados em Go. Alterar binário de privilégios depende de decisão. |
| 10. Vulnerabilidades dos pacotes Debian | Pendente | Sem upgrade Debian elegível na simulação de apt. Reavaliar novas publicações de segurança. |
| 11. Segurança do PostgreSQL | Validado | SCRAM por socket e TCP, senha incorreta rejeitada e papel ia sem administração. |
| 12. Redis | Validado | Mantidos noeviction, 96 MiB e uma CPU. Inicialização sem privilégios e sem novo erro de permissão. Monitorar starvation. |
| 13. Worker e gerenciamento de recursos | Implementado | Presença independente, concessão, timeouts, fila e métricas. Cancelamento de thread mantém ressalva operacional. |
| 14. Remoção das funcionalidades musicais | Validado | Remoção preservada. Nenhum recurso musical reintroduzido. |
| 15. Avisos de depreciação TypeScript | Validado | TypeScript 7.1.2 e verificação adicional 6.0.3, sem reintroduzir flags obsoletas. |
| 16. Comparação com a versão antiga do GitHub | Validado | Histórico e código antigo consultados localmente apenas como referência. |
| 17. Recuperação da sidebar direita | Implementado | Galeria lateral, PDF, imagens, código e documentos. DOCX e XLSX com leitura parcial e limites explícitos. |
| 18. Conversão automática de textos e códigos em arquivos | Validado | Colagem reversível de código e textos extensos, inclusive linha única. Preservação ao exceder o limite. |
| 19. Upload, cancelamento e exclusão de arquivos | Validado | Upload no envio. Remoção anterior é local. Interrupção por navegação e exclusão entre abas exercitadas. |
| 20. Testar o chat sem créditos na OpenAI | Validado | Mock identificado, configuração restrita, SSE, erros e artefatos locais. Sem credenciais de teste reais. |
| 21. Auditoria comparativa completa | Validado | Matriz funcional abaixo. A comparação remota de branches fora do Git disponível não foi feita. |
| 22. Auditoria de memória, contexto e persistência | Validado | Auditorias comparadas com 0002 e lacunas de contexto, retenção e retries confirmadas nas fontes. |
| 23. Arquitetura de gerenciamento de contexto (Context Engineering) | Implementado | Contexto limitado e reconstrução testada com transporte simulado. Qualidade com provedor real pendente. |
| 24. Sistema de memória inteligente | Validado | Memória explícita por escopo, FTS, versões, precedência, invalidação e isolamento. Sem extração automática. |
| 25. Armazenamento persistente e ciclo de vida dos arquivos | Validado | Política aprovada. Quotas, disco, integridade, deduplicação, vínculos, reinício e restauração exercitados em isolamento. |
| 26. Worker, reconciliação e recuperação de exclusões | Validado | Contenção de workers, terceira tentativa, provedor ausente, recuperação manual e falha após exclusão remota simulada. |
| 27. Cache, custos e integração com a OpenAI | Implementado | Caches e consumo separados. Contratos do SDK testados com transporte local. Valores de cobrança reais bloqueados. |
| 28. Modularização das novas responsabilidades | Implementado | Extensões nas camadas atuais de API, serviços, provedor, worker e interface. |
| 29. Critérios adicionais de aceitação | Implementado | Critérios locais exercitados. Amostra de carga curta. Extremos de carga e validação paga não realizados. |
| 30. Relatórios e arquivos auxiliares | Validado | Materiais antigos preservados. Relatórios, backups, ferramentas e segredos fora do build. |
| 31. Validação final | Validado | Resultados de validação local e achados de segurança registrados abaixo. |
| 32. Ordem de trabalho | Validado | Etapas e dependências registradas antes do desenvolvimento. Checkpoints privados e migrations ensaiadas. |
| 33. Considerações finais | Implementado | Documentação, operação, limitações e decisões pendentes registradas. |
| 34. Sidebar esquerda, roteamento e gerenciamento de conversas | Implementado | URL, busca, navegação, histórico, gestão e exclusão validados. Compartilhar e Trancar bloqueados por aprovação. |

**Estados.** Validado indica que as evidências cobrem o comportamento descrito naquela linha. Implementado indica código disponível com validação parcial ou ressalvas. Pendente indica etapa futura. Bloqueado exige decisão, publicação externa ou autorização de custos. Em implementação é usado durante o desenvolvimento. Nenhuma aprovação foi presumida para publicar links ou ativar serviços pagos.

## Memória e histórico

- A referência funcional é o commit local indicado no topo. No início da continuidade, a versão 0002 gravava as notas, mas o gateway dependia da continuidade remota. A seleção de quatro mensagens para políticas não reconstruía o diálogo. A interface perdia a identidade da conversa no reload. O armazenamento mantinha referências remotas temporárias. A fila podia esgotar tentativas com o arquivo ainda marcado para limpeza.
- A rota `/` mantém um rascunho. O primeiro envio usa `POST /api/v1/conversations/responses`. Conta, projeto, anexos e estado são validados na transação de criação da conversa, execução e mensagem. O evento ready fornece o UUID local para `/c/{uuid}`. Um clique duplicado com o mesmo request_id recebe conflito e o cliente consulta `GET /api/v1/runs/{request_id}`. A rota anterior de criação explícita permanece por compatibilidade. A interface não a utiliza ao iniciar um novo chat.
- Só a sessão proprietária pode recuperar recursos. O UUID não concede acesso. O fallback da SPA cobre a raiz e um segmento após /c/. Rotas de API e arquivos ausentes mantêm seus códigos HTTP. A busca usa índices GIN com configurações simple e portuguese, filtros de projeto, titular, exclusão e arquivo, debounce de 280 ms e cursor. Os resultados são ordenados por fixação, atividade e UUID. Há paginação independente de mensagens. Títulos são locais, editáveis e estáveis.
- A navegação durante o envio pede confirmação. Confirmar aborta o canal e descarta eventos tardios daquela execução. Ao reabrir, o banco indica o estado persistido. BroadcastChannel sincroniza abas e o evento online recarrega o estado atual. O navegador consulta a cada quatro segundos somente uma execução ativa sem stream local. Rascunhos são textos em memória da aba e desaparecem no logout ou reload. Anexos ainda em edição não são persistidos na troca.
- Cada nota é manual, por chave e versão. A interface envia a versão para detectar edições concorrentes. A mesma chave prioriza conversa, depois projeto, depois conta. A busca seleciona até 12 correspondências por termos e preferências `sempre_`, ordenadas por escopo e atualização e deduplicadas por texto normalizado. Uma alteração inválida ou concorrente não confirma alterações de contexto. Mudança de projeto, edição e exclusão invalidam resumo e referências de continuidade afetadas. Arquivos intencionalmente anexados ao chat preservam o próprio vínculo ao mover. O vínculo independente do projeto continua no projeto original.
- Histórico, notas, resumo e cache têm ciclos de vida separados. O gerenciador prioriza os últimos 16 registros de turnos completos do mesmo provedor. Mensagens legadas sem vínculo com runs permanecem identificáveis no histórico e elegíveis à reconstrução real. O mock não reintroduz memórias citadas nas próprias respostas de diagnóstico. Ao editar uma nota, mensagens antigas que já contêm seu texto não são reescritas.
- A compactação é extrativa e incremental, até 64 mensagens antigas por chamada. Registra intervalo, versão por provedor e atualização. Uma versão inválida ou limite final ausente aciona reconstrução. Conserva o histórico integral. Usa trechos recentes e heurísticas para decisões, sem garantia de interpretação semântica. Históricos muito longos podem exigir vários turnos para alcançar a janela recente. O limite padrão adicional é 16.384 unidades estimadas, com margem para saída, ferramentas, anexos e enquadramento. O cálculo usa bytes UTF-8, não reproduz a tokenização real nem o custo visual de documentos.
- Se a OpenAI confirma perda de `previous_response_id` ou da conversa antes do primeiro texto, o gateway pode reconstruir localmente uma vez. As instruções são reenviadas. Dados recuperados não ganham papel privilegiado. O histórico completo não é repetido junto com a continuidade remota. Nomes de anexos são referências históricas. O conteúdo exige seleção autorizada. Resultados textuais de ferramentas entram pela resposta concluída. O estado de execução de um container expirado não é reproduzido.
- A exclusão confirmada bloqueia URL, busca, leitura, novos envios e arquivos exclusivos. O worker ou a conclusão da geração finaliza a remoção após cessar o uso. A auditoria de requisições excluídas impede reenvio tardio com o mesmo identificador. Mensagens, runs, resumos e notas exclusivas saem do banco. A aba Arquivos expõe tarefas pendentes e falhas recuperáveis. Não apagar dados compartilhados para contornar falhas. Ver [retenção e recuperação](ARQUITETURA.md#backup-e-recuperação).

## Arquivos, limites e simulação

| Classe | Regra |
| --- | --- |
| Rascunho | Permanece no navegador até enviar. O X remove apenas o anexo em edição. |
| Temporário local | Envio sem vínculo, elegível à limpeza após TEMPORARY_HOURS, inicialmente 24 horas. |
| Permanente local | Um ou mais vínculos com conversa, projeto ou biblioteca. Sem expiração automática. Manter uma cópia independente antes de excluir o último vínculo que deseja descartar. |
| Órfão local | Objeto publicado sem referência confirmada. O reconciliador contabiliza objetos antigos e os preserva para investigação. Partes .part antigas no padrão privado são descartadas. |
| Cópia remota de entrada | Expiração independente de 24 horas. Nova transferência só para operação autorizada que volte a selecionar a cópia local, após checagem de integridade e tipo. |
| Artefato | Captura assíncrona quando o provedor disponibiliza referência autorizada. O mock cria o próprio exemplo local. Arquivos antigos sem cópia recuperável não são fabricados. |

As variáveis do Compose são `STORAGE_USER_MIB=2048`, `STORAGE_TOTAL_MIB=10240`, `STORAGE_RESERVE_MIB=512` e `TEMPORARY_HOURS=24`. Para mudar, defina as variáveis no processo do Compose e recrie os serviços de aplicação de forma coordenada. O diretório de objetos pertence ao UID 10001 e tem modo 0700. Confirme o espaço no host e no volume da VM Docker. A reserva usa o espaço informado pelo filesystem do container, que pode divergir do espaço físico em um disco virtual expansível.

Um SHA-256 idêntico na mesma conta é contabilizado uma vez. Contas diferentes não compartilham caminhos ou deduplicação. A cota mede bytes dos conteúdos referenciados, incluindo os que aguardam exclusão física. Cópias de backup e órfãos fora dos metadados ocupam disco à parte. O servidor recusa novas gravações ao exceder cota ou reserva e mantém arquivos existentes. O usuário gerencia os vínculos pela biblioteca. Falhas entre filesystem, provedor e transação ainda podem exigir reconciliação. Não há transação distribuída com a OpenAI.

O Composer reconhece trechos de código a partir de 64 caracteres e converte textos que ultrapassariam 24.000 caracteres, inclusive em linha única. A detecção é heurística. A prévia de texto lê até 128 KiB, imagens, documentos e PDF até 16 MiB. PDF em canvas admite ajuste de página e largura, zoom e limite de pixels. A prévia contém texto de DOCX e valores salvos da primeira planilha XLSX, até 200 linhas e 32 colunas. XML ativo, fórmulas e scripts não são executados. Arquivos .doc e .xls não têm renderização interna. Não há conversor completo de Office, antivírus ou interpretação visual de HTML.

Mock de desenvolvimento ou teste não cria cliente externo, consome créditos ou simula uma operação remota bem-sucedida. O ditado do navegador fica indisponível nesse modo porque pode processar voz fora do computador. O provedor real continua separado. A configuração de produção recusa mock e exige origens HTTPS. A política de ferramentas e o modelo precisam ser compatíveis com a conta real antes de qualquer homologação. Ver [comandos de simulação](../README.md#usar-a-aplicação-no-docker-desktop).

## Comparação funcional com o Git

Classificação por comportamento observável no código. O levantamento usa a árvore de 421 arquivos em `ec3ad3c`, a cópia de trabalho 0002, as auditorias locais e os testes da revisão 0004. A presença de um módulo antigo não prova que todas as suas integrações funcionavam.

| Área | Classificação atual | Mudança e referência para verificação |
| --- | --- | --- |
| OpenAI e Responses API | Aprimorada | O SDK e o gateway consolidam a antiga lógica dispersa. Streaming por POST, parâmetros omitidos quando incompatíveis, limites por sessão e separação do mock. |
| Conversas e rotas | Aprimorada | O cliente antigo tinha operações desconectadas. A versão 0002 já persistia, sem identidade na URL. Agora há criação atômica, recibo, link privado e edição persistente em api/library.py e api/ai.py. |
| Histórico e busca | Aprimorada | Leitura autorizada em páginas, cursor estável, busca de conteúdo e título, estado da execução e retomada por UUID. |
| Projetos | Aprimorada | Associação, movimentação, filtro e isolamento. Exclusão com vínculos é protegida. Ainda sem administração extensa de projetos na interface. |
| Memória | Aprimorada | O cadastro 0002 estava desconectado do prompt. services/memory.py e services/context.py recuperam notas por escopo e resumos sem embeddings. |
| Uploads e cancelamentos | Aprimorada | A pré-seleção fica local. Progresso, interrupção, cancelamento de upload em partes e recuperação por volume privado. A interrupção externa pode não ser confirmável. |
| Colagem e prévias | Parcialmente implementada | O comportamento útil de converter e reverter código e visualizar PDF voltou em componentes atuais. A visualização de Office é parcial. HTML ativo e iframe legado ficaram fora. |
| Streaming e falhas | Aprimorada | Eventos limitados ao pedido que os originou, erro de geração preserva o turno, heartbeat e reconstrução apenas em perda confirmada. |
| Redis e cache | Simplificada | Limitação e disponibilidade têm TTL. Nenhum cache de respostas ou de notas entre usuários. O cache de políticas é local ao processo. |
| PostgreSQL | Aprimorada | Modelo relacional conectado, índices, migrations, FK, autorização e fila transacional. Dados principais preservados. |
| Políticas e seleção de ferramentas | Simplificada | Classificação local preservada para web e execução de código. A escolha explícita e as permissões do servidor controlam a oferta. Sem execução autônoma de ferramentas sugeridas. |
| Web Search | Preservada | Parâmetros, domínios e fontes no gateway. Resultado remoto não confirmado. |
| Code Interpreter | Preservada | Seleção de container, limites e anexos do titular. Sem shell no computador. Contratos testados com transporte controlado. |
| File Search | Parcialmente implementada | Requer administrador e índices remotos configurados. A busca de histórico e memória usa PostgreSQL local. |
| Geração de imagens | Não confirmada | Contrato e captura vinculada à resposta presentes. Sem chamada com créditos. |
| Arquivos gerados e artefatos | Aprimorada | Armazenamento, download, reuso e recuperação da captura. Ciclo externo completo não homologado. |
| Telemetria | Aprimorada | Eventos, métricas de manutenção e agregados. Sem corpo de conversa no log operacional. Sem coletor distribuído. |
| Custos e tokens | Aprimorada | Uso reportado e estimativa em microdólares separados. Não há simulação de consumo ou garantia de preço final. |
| Segurança, autenticação e autorização | Aprimorada | Sessão HttpOnly, titular no banco, Argon2id, CSRF e limite de acesso. Rotas de terceiros não expõem sua existência. |
| Validação, middlewares, CORS e erros | Aprimorada | Modelos restritos, validação de anexos, origens explícitas, CSP e mensagens externas tratadas. |
| Contratos de API | Aprimorada | Zod, FastAPI, OpenAPI de desenvolvimento e coordenação do SSE. Operações antigas de conversa e memória permanecem disponíveis. |
| Testes | Aprimorada | Banco, Redis, transporte do SDK, fila e navegador integrados. Ensaios de restauração e de atualização de schema com dados. |
| Implementações antigas duplicadas de DOM e cliente HTTP | Obsoleta | Mantidas apenas como referência técnica no Git. |
| Funções musicais | Removida | Decisão intencional mantida em UI, políticas e testes. |

O conteúdo recuperado prioriza acesso ao histórico, memória efetiva, colagem reversível e inspeção de anexos, que evitam perda de trabalho. Uma prévia fiel de formatos de escritório complexos, execução multietapas e busca semântica exigem avaliação separada de custo, segurança e consumo antes de ampliar o escopo.

## Fila, cache e custos

- PostgreSQL guarda sessões e tarefas. O worker usa SKIP LOCKED, lease de 120 s, timeout da operação de 90 s, backoff limitado e três tentativas. A conclusão exige a mesma concessão. O heartbeat é renovado a cada 25 s e vence em 150 s. A manutenção busca até 50 expirados de cada vez e verifica execuções abandonadas. O reconciliador de objetos antigos roda aproximadamente a cada hora.
- A transição de limpeza é queued → running → done, ou queued para nova tentativa, ou failed. Reprocessar uma falha exige ação autenticada do titular. 404 remoto confirmado é idempotente. Falta de permissão e provedor desativado não comprovam remoção. Cancelar a espera de asyncio.to_thread não encerra necessariamente o cálculo. Não há executor de código arbitrário nesse worker.
- Redis mantém limitadores `ia:v1:limit:*` com janela usual de 60 s, presença `ia:v1:worker` e contagem `ia:v1:storage:orphans` por 7.200 s. A política noeviction evita descarte silencioso de limites. Falha de acesso interrompe requisições protegidas. Não há cache distribuído de prompts, documentos, respostas ou consultas FTS. O isolamento usa as próprias consultas por titular, projeto, escopo e versão. O classificador serializa inicialização local e invalida com alterações no feedback. O Redis não controla o prompt caching do provedor.
- `/runs` separa provedor, modelo, entrada, saída, tokens em cache e estimativa. O SDK não repete automaticamente respostas com cobrança incerta. O gateway trata erros de saldo, credenciais, limite temporário e timeout. As estimativas não incluem todas as ferramentas, contexto longo ou armazenamento. Não são fatura. Casos reais dependem de autorização e créditos.

## Imagens e dependências

Docker Scout 1.28.0, imagens locais Linux amd64. Inventários SPDX e relatórios locais em `.tools/validation/scout`. A contagem de cada imagem é independente. Não some os resultados, que contêm pacotes compartilhados.

| Imagem | Total | Críticas | Com correção indicada pelo Scout | Sem correção indicada |
| --- | ---: | ---: | ---: | ---: |
| ia-api | 35 | 2 | 0 | 35 |
| ia-worker | 35 | 2 | 0 | 35 |
| ia-migrate | 35 | 2 | 0 | 35 |
| redis:8.12.2-trixie | 35 | 2 | 0 | 35 |
| postgres:19.0-trixie | 143 | 6 | 66 | 77 |
| node:26.15.1-trixie-slim, estágio de build | 64 | 2 | 28 | 36 |
| python:3.15.3-slim-trixie, base anterior à limpeza | 38 | 2 | 3 | 35 |

O runtime da aplicação não inclui pip, ensurepip ou setuptools. Os dois achados críticos na camada Debian do runtime aparecem em Perl. Os quatro testes de apt em containers descartáveis não ofereceram upgrades elegíveis. Ausência de pacote corrigido não significa ausência de risco. O Scout identifica componentes e versões, sem provar explorabilidade no fluxo da aplicação.

Os 66 achados corrigíveis do PostgreSQL concentram-se em Go stdlib 1.24.6 e x/sys 0.1.0 do gosu. Atualização do Go em outro ambiente não corrige binários já compilados. Avaliar uma imagem oficial atualizada ou build isolado reproduzível antes de substituir o binário de privilégios. Fontes consultadas incluem [gosu 1.20](https://github.com/tianon/gosu/releases/tag/1.20) e [histórico do Go](https://go.dev/doc/devel/release). O estágio Node tem achados em tar, glob, minimatch e postcss-selector-parser. Foram preservados o npm oficial 12.2.3, o npm global do Windows e os experimentos locais separados. Não foi incorporado fork. O inventário do Node de origem não é uma varredura de cada estágio intermediário do build.

## Validação e checkpoints

- **Backend.** 92 testes aprovados sem ignorados na suíte com IA_INTEGRATION, incluindo os dez casos de integração anteriores. Ruff, formatação, ty, uv lock, sync, pip check e pip-audit locais passaram. A simulação do transporte oficial cobriu reconstrução de contexto, versões e exclusão de memória, expiração, reenvio, consumo e tratamento de falhas.
- **Interface.** TypeScript 7 e verificação adicional 6, ESLint, Prettier, build e npm audit passaram. 12 testes Vitest e 10 casos Playwright, cinco em Chromium e cinco em emulação mobile. O teste adicional de navegador integrado usou o bundle, a API, o banco e a fila reais de teste. A navegação entre abas incluiu exclusão enquanto o upload estava pendente no navegador. JS inicial de 414,01 kB sem compressão. PDF e Office carregam sob demanda.
- **Migração.** `ops/check_migrations.py` criou um destino novo, carregou conta, projeto, conversa, mensagem, nota e metadado remoto em 0002, aplicou a revisão 0004 e comparou conteúdo e identificadores. Alembic check sem divergências. O banco principal tinha uma conta e nenhuma conversa, mensagem, memória, tarefa, projeto, execução ou recurso. As contagens e os conjuntos de IDs dessas oito tabelas coincidiram antes e depois.
- **Docker.** Compose validado, serviços saudáveis e migrate com saída 0. API e worker sob UID 10001, raiz somente leitura, sem capabilities. Redis sob usuário redis e rede de dados privada no ambiente principal. Só a API é publicada em loopback. O aviso de permissões do Redis não reapareceu na conferência. Uma ocorrência anterior de starvation breve não autoriza concluir que o problema foi eliminado em qualquer carga.
- **Recuperação.** `ops/check_stack.py` conferiu fixação, arquivo, sessão, mensagens e conteúdo após reiniciar os quatro serviços isolados. O ensaio `snapshot-20261226-211716-f2d0530e` restaurou quatro objetos e o banco em `ia_recovery_e42298050951`. As cópias principais antes e depois da migração são `snapshot-20261226-211719-af4a53d7` e `snapshot-20261226-211838-be1ff4cd`, com zero objetos referenciados. Preservadas localmente em `.tools/backup`. A restauração de ensaio usa apenas dados sintéticos.
- **Parada.** O PostgreSQL isolado excedeu o prazo padrão durante um checkpoint e saiu com 137, sem OOM. A recuperação WAL terminou, pg_dump leu quatro bases isoladas e a instância de teste e a restauração tinham as mesmas 26 mensagens, uma nota e quatro referências. A nova parada com prazo de 100 s terminou com código 0. O procedimento de reinício do teste e os comandos de operação usam esse prazo. A instância principal permaneceu ativa.
- **Recursos.** Três amostras no Compose isolado durante nove respostas locais, nove buscas e nove leituras paginadas, com memória manual. Total dos quatro containers entre 249 e 270 MiB. API de 109,2 a 110,2 MiB, CPU de 8,54% a 18,31%. Worker de 98,43 a 116 MiB, até 67,39% de CPU no início. PostgreSQL até 35,03 MiB, Redis até 10,32 MiB. Diretório de objetos com 28 KiB nesse ensaio pequeno. Os valores não incluem toda a VM, o navegador, o sistema ou ferramentas de build. Não houve ensaio de saturação prolongada, disco de 10 GiB cheio ou carga de produção.

## Decisões pendentes

1. **Bloqueado por autorização e créditos.** Homologação de chamadas reais, ferramentas, retenção do provedor, faturamento, qualidade semântica e geração externa. O mock não valida esses aspectos.
2. **Bloqueado por aprovação.** Compartilhamento público somente após contrato de snapshot explícito, prévia, token aleatório revogável, validade, auditoria, limites de acesso e revogação na exclusão. Para Trancar, propor reautenticação, limitação de tentativas, desbloqueio temporário e recuperação da conta, aplicados também em arquivos, busca, contexto e caches. Não há controles inativos nem links públicos.
3. **Pendente.** Avaliar pgvector apenas com corpus autorizado e medições de compatibilidade com PostgreSQL 19, dimensões, recall, memória e custos. Nenhum modelo adicional ou serviço vetorial instalado. Extração automática de fatos exigiria consentimento e política de origem e retenção.
4. **Pendente.** Atualizações oficiais de imagens, reavaliação de riscos, carga de longa duração e retenção cifrada de backups. O backup atual é manual e não cifra automaticamente os arquivos locais. Não há promoção automática nem reativação de dados apagados em restaurações.

Para reprodução consulte [setup de testes](../backend/README.md#reproduzir-a-validação-isolada-no-windows), [arquitetura](ARQUITETURA.md) e [interface](../frontend/README.md).
