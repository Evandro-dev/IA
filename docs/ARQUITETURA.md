# Arquitetura e operação

## ADR 001 · Aplicação modular

Mantivemos FastAPI, Python e Vite. Há um processo HTTP e um worker que compartilham os módulos da aplicação. O frontend React é compilado separadamente. Servir os arquivos estáticos pela API em uma única origem reduz a configuração de cookies e dispensa outro processo no ambiente local.

```text
Navegador React  ── JSON, multipart, SSE ──► FastAPI
                                              ├── PostgreSQL ◄── worker
                                              ├── Redis      ◄── worker
                                              └── SDK OpenAI ◄── worker de limpeza
```

| Caminho | Responsabilidade |
| --- | --- |
| backend/app/main.py | Composição da aplicação, ciclo de vida, saúde e rotas |
| backend/app/config.py | Configuração validada, limites e capacidades |
| backend/app/auth.py | Validação da sessão, CSRF, administração e limites |
| backend/app/services/identity | Credenciais, sessões, provas, cadastro e federação |
| backend/app/infra/identity_models.py | Provas temporárias, fila de correio, aceites e vínculos externos |
| backend/app/infra/mail.py e oidc.py | Transporte SMTP e integração com provedores |
| backend/app/api | Transporte, políticas de borda e recursos REST |
| backend/app/domain | Entradas, respostas, invariantes e arquivos |
| backend/app/services | Início, continuidade, conclusão, consumo e auditoria |
| backend/app/infra | Modelos SQLAlchemy e recursos compartilhados |
| backend/app/ai | Catálogo, SDK assíncrono, metadados, arquivos e containers |
| backend/app/policies | Classificação local, regras, exemplos, avaliação e feedback |
| backend/app/worker.py | Reserva de tarefas duráveis e recuperação |
| backend/migrations | Histórico explícito do esquema Alembic |
| backend/tests | Testes de contrato, dados, infraestrutura e navegador |
| frontend/src/app | Ciclo da sessão e composição da interface |
| frontend/src/features | Conversa, projetos, memória, arquivos e tarefas |
| frontend/src/shared | Cliente HTTP, SSE, validação, diálogo e armazenamento |
| frontend/src/styles.css | Entrada Tailwind e tokens por tema |
| frontend/e2e | Testes com respostas controladas e navegador integrado |
| ops | Inicialização, credenciais locais e execução no Windows |

As rotas CRUD curtas usam a sessão diretamente. O fluxo com múltiplos efeitos é orquestrado em services. O acesso ao provedor fica em ai, com o cliente criado uma vez por processo. O mock implementa eventos assíncronos locais para desenvolvimento e testes. Usa o mesmo ingresso HTTP, autenticação, transações, SSE e conclusão. Não cria um cliente da OpenAI. O adaptador real usa o SDK oficial.

## ADR 002 · Identidade e transporte

Senhas passam por Argon2id. O banco armazena o digest do identificador de sessão e um token CSRF. A sessão dura 12 horas por padrão. Novas sessões expiram também por 60 minutos de inatividade. Consulte [políticas, configuração e homologação](IDENTIDADE.md). Cookie HttpOnly e SameSite Strict, com Secure em produção. Login exige Origin permitido. Operações autenticadas de escrita exigem também X-CSRF-Token, retornado pelo login e pela leitura da sessão. A autorização considera o usuário da sessão e o proprietário no banco. O papel administrativo permite avaliar políticas, registrar exemplos e ler métricas agregadas. Não há cadastro público.

O middleware limita a leitura mesmo com transferência fragmentada, registra método lógico da rota, duração, status e identificadores, e aplica CSP, proteção de frame, nosniff, política de referência e permissões. O ID de correlação precisa ser UUID. Evite logs de query, cabeçalhos, corpo, conexões e exceções do provedor. Com proxy, configure IPs confiáveis explicitamente antes de habilitar cabeçalhos encaminhados. A limitação por IP enxerga o proxy se não houver configuração explícita.

## Contrato

O contrato de desenvolvimento em `/openapi.json` descreve as operações disponíveis. A tabela usa o prefixo `/api/v1`. As respostas de erro da aplicação têm code e message. 401 indica sessão ausente ou expirada, 403 indica política, 404 também protege a existência de recursos alheios, 409 indica conflito, 413 e 415 indicam limites de upload, 422 indica validação, 429 indica limite e 503 indica dependência indisponível. O middleware de host/CORS pode responder antes do envelope da aplicação.

| Acesso | Métodos e caminhos |
|---|---|
| Público | POST /auth/login, GET e HEAD /health/live e GET /health/ready sem prefixo para saúde |
| Sessão | GET e DELETE /auth/session, POST /auth/reauthenticate, GET e PUT /settings |
| Identidade | [Cadastro, recuperação, conta, dispositivos e OIDC](IDENTIDADE.md#contratos) |
| Projetos | GET e POST /projects, GET e DELETE /projects/{id} |
| Conversas | GET e POST /conversations, GET, PATCH e DELETE /conversations/{id}, GET /conversations/{id}/messages |
| Memória explícita | GET /memory, /memory/entries e /conversations/{id}/memory, PUT e DELETE /memory/{key} e /conversations/{id}/memory/{key} |
| IA | GET /capabilities, POST /conversations/responses e /conversations/{id}/responses, GET /runs e /runs/{request_id} |
| Arquivos | POST multipart com campo file e GET /files, GET e DELETE /files/{id}, GET /files/{id}/content e /files/storage/usage, POST /files/{id}/keep |
| Containers | GET e POST /containers, GET e DELETE /containers/{key}, POST /containers/{key}/files/{file_id} e /containers/{key}/sync |
| Tarefas | GET e POST /tasks, PATCH /tasks/{id}, GET /tasks/{id}/events e /tasks/maintenance, POST /tasks/maintenance/{id}/retry |
| Administração | GET /admin/metrics e /admin/policies/eval, POST /admin/policies/preview e /admin/policies/feedback |

Projetos, conversas e histórico aceitam limit de 1 a 100 e offset de 0 a 1000000. Conversas seguem atividade mais recente. Mensagens retornam em ordem cronológica dentro de cada página, a partir das mais recentes. Tarefas e conversas admitem project_id. Tarefas retornam até 50 registros. Recursos e execuções retornam até 100. O painel pagina conversas por cursor de 24 em 24, o chat traz 40 mensagens por página com before e a biblioteca lista 50 vínculos por vez. A lista de projetos é limitada a 100. O servidor busca com q, state e project_id no escopo autenticado.

O fluxo de geração recebe um UUID request_id, text, attachments com IDs locais e mode. Flags opcionais são web, code, image e file_search. A restrição única por usuário previne execução duplicada, com resposta 409. Há uma execução ativa por conversa. Mensagens e execução são gravadas antes da chamada. A API transmite eventos ready, delta, activity, recovery, completed ou error. Comentários periódicos mantêm o canal ativo. O consumidor lê sob demanda. Interrupção fecha o stream e sinaliza cancelamento local, sem garantia de estorno ou interrupção da cobrança remota.

## ADR 003 · Dados e fila

O PostgreSQL é a fonte de verdade. A migration 0001 cria contas, preferências, sessões, projetos, conversas, mensagens, recursos, execuções, tarefas e auditoria. A 0002 adiciona memória explícita limitada a 2.000 caracteres por chave, vinculada à conversa e excluída em cascata. A 0003 preenche o titular das notas existentes, amplia escopos, inclui versões, origem manual, resumos, índices textuais, vínculos de arquivos, dados do provedor e estado de falha das tarefas. A 0004 adiciona removed_at para bloquear acesso durante a exclusão. A 0005 preserva credenciais e sessões legadas e adiciona perfil e e-mail. A 0006 cria provas, fila de correio e aceites. A 0007 registra vínculos OIDC. A interface edita por versão e o contexto recupera as notas elegíveis. Ver [algoritmo e limites](CONTINUIDADE.md#memória-e-histórico).

A reserva de trabalho usa FOR UPDATE SKIP LOCKED. O worker grava uma concessão por 120 s e uma tentativa. Uma conclusão antiga não publica resultado depois de cancelamento ou nova reserva. Após erro recuperável o worker repete com espera exponencial, até três tentativas. As operações precisam tolerar repetição. Estados públicos são pending, queued, running, done, failed e cancelled. Ações são approve, cancel e resume. Retomar reinicia o trabalho local. O cancelamento invalida a concessão, mas o cálculo já iniciado numa thread pode continuar até retornar. O worker marca execuções de IA abandonadas após 10 minutos e descarta sessões expiradas. A presença do worker é renovada a cada 25 s com TTL de 150 s. O progresso é acompanhado separadamente nas métricas de fila, com data mais antiga, tentativas e falhas. O timeout de 90 s cobre a execução externa. A confirmação no banco confere o lease antes de publicar.

Redis usa ia:v1 para limitadores atômicos, presença e estado temporário do OIDC. Sessões e tarefas sobrevivem ao reinício do Redis. Não há cache compartilhado de respostas, prompts ou documentos. O Compose usa noeviction e 96 MB para impedir remoção silenciosa de contadores. Falha nas dependências interrompe o acesso protegido. O classificador em memória armazena uma instância por processo com invalidação por modificação do feedback, usa até 2.000 exemplos recentes e serializa a inicialização. O arquivo local de feedback contém o texto enviado deliberadamente por um administrador. Trate-o como dado privado.

## Arquivos, exclusão e retenção

A API verifica sessão antes de interpretar multipart. Há um arquivo por pedido, limite padrão de 64 MiB por upload e por turno, dez anexos por turno. São verificados nome, extensão, tipo declarado e prefixos binários. Textos passam por validação UTF-8 em blocos e filtro de alguns padrões de credenciais. Arquivos ocultos são recusados. A verificação não substitui inspeção antimalware ou detecção completa de segredos. Nunca envie credenciais. Prévia do navegador usa URL de objeto temporária e escapa textos.

No Compose o conteúdo é persistido em `objects` com SHA-256 por proprietário, área privada e publicação atômica. A gravação é incremental. Apenas anexos selecionados para uma operação real seguem para a OpenAI. Acima de 8 MiB a API usa Uploads com partes ordenadas e tenta cancelar transferências incompletas. Arquivos de entrada remotos expiram em 24 horas independentemente da retenção local. Containers explícitos expiram após 20 minutos sem uso. A tarefa capture tenta guardar localmente artefatos referenciados por respostas. Perdas anteriores à captura e anexos legados sem cópia local podem ser irrecuperáveis.

A exclusão bloqueia a leitura e novos envios. O fluxo ativo verifica o bloqueio no heartbeat e na conclusão. Se o processo desaparece, a manutenção identifica a execução interrompida. A remoção definitiva de mensagens, execuções, resumos e notas da conversa agenda a limpeza dos recursos exclusivos na mesma transação. As cópias independentes e notas de outros escopos permanecem. A auditoria mantém identificadores, horários e eventos, inclusive o request_id para bloquear recriação tardia. A exclusão de projeto com conversas, arquivos ou tarefas é recusada. Arquivos excluídos retornam 202 e a última referência determina a remoção física.

O worker trata ausência remota confirmada como conclusão. Remove itens antes da conversa remota e agenda respostas, arquivos e containers por recurso. Imagens geradas dependem da exclusão da resposta original. Consulte os contratos de [conversas](https://developers.openai.com/api/reference/resources/conversations/methods/delete), [respostas](https://developers.openai.com/api/reference/resources/responses/methods/delete), [arquivos](https://developers.openai.com/api/reference/resources/files/methods/delete) e [containers](https://developers.openai.com/api/reference/resources/containers/methods/delete). Falhas permanentes e provedor desligado deixam uma tarefa recuperável. A aba Arquivos permite tentar novamente após corrigir a causa. Não há garantia de apagamento imediato de cópias em terceiros.

## Backup e recuperação

Na raiz com o Compose ativo, execute `py ops/backup.py`. O script segura o mesmo advisory lock 703821 usado na publicação e limpeza de arquivos, exporta um snapshot repetível do PostgreSQL, usa pg_dump em formato custom e copia os objetos distintos do manifesto. A escrita de arquivos pode aguardar durante o backup. Em `.tools/backup/snapshot-*` o manifesto só é gravado após verificar o catálogo do dump, caminhos, conjunto de referências e SHA-256. Pastas incompletas não devem ser promovidas. O script não captura credenciais, o volume de políticas, cópias exclusivamente remotas nem órfãos sem referência.

1. Mantenha a cópia e as credenciais em local privado, cifrado e com acesso restrito. Os arquivos gerados pelo script não são cifrados automaticamente. Não há expurgo automático de backups, logs de auditoria ou dados vinculados. Uma exclusão no aplicativo não altera snapshots anteriores. Definir retenção de backups antes de automatizar.
2. Exercite `py ops/backup.py --test` com o projeto isolado conforme [procedimento de testes](../backend/README.md). Cria outro banco com nome aleatório, restaura o dump com pg_restore e compara referências restauradas e bytes em diretório novo. Não ativa a API sobre a restauração.
3. Para recuperação real, valide hashes do manifesto e restaure apenas em novos destinos isolados, sem worker nem credenciais de provedor. Valide revisão, titulares, vínculos, referências, objetos e permissões 0700 do UID 10001. Preserve a instância anterior.
4. Antes de qualquer promoção, reconcilie a auditoria posterior ao snapshot, reaplique exclusões e revogações, invalide sessões antigas e confira a fila sem reproduzir efeitos externos. Se faltar evidência suficiente, mantenha a cópia isolada. Não há promoção automática ao ambiente principal.

## ADR 004 · Modelos e evolução dos agentes

Os modos auto e thinking usam GPT-6.3 Astra com esforço medium e high. O modo fast usa GPT-6.2 Sol com low. O catálogo fica em app/ai/catalog.py. A escolha é explícita e os classificadores locais auxiliam na busca web e na reutilização de container. As políticas não autorizam ferramentas. Não há segunda chamada de modelo para classificação.

Limites iniciais de 4.096 tokens de saída, três chamadas de ferramenta por resposta, 20 chamadas de geração por sessão e 90 segundos por execução. O SDK tem retries automáticos zerados. No máximo uma repetição para perda de contexto ou continuação opcional de código sem texto. Um ID de resposta anterior ou uma conversa remota opcional preserva contexto. A persistência remota usa store=true quando a integração é ativada. Quando o provedor confirma uma referência de contexto ausente, o gateway reconstrói o contexto com dados locais, mantém instruções, remove referências incompatíveis e repete uma vez antes do primeiro delta. O resumo não preserva integralmente os detalhes remotos. O limite de sessão não engloba operações de arquivos e containers. Custos estimados em microdólares usam a tabela Standard para contexto curto e gravação de cache de 30 minutos. Excluem ferramentas, imagens, armazenamento, faixas de contexto longo e eventuais cobranças sem usage. Não são uma trava financeira.

Ainda não há executor de shell local, navegador autônomo, servidor MCP configurável pelo cliente, planejador multietapas ou sistema multiagente. Os dois jobs locais fazem avaliação e recomendação de ferramentas. Um executor futuro precisa de workspace separado por proprietário, identidade sem privilégios, rede negada por padrão, cota de disco, memória, CPU e processos, timeout, coleta limitada de stdout e stderr, autorização por ação, trilha de eventos e checkpoints. Não montar o socket Docker nem o diretório pessoal. Validar argumentos estruturados no servidor antes de dispatch. Introduzir Agents SDK, MCP ou pgvector quando houver ferramenta ou corpus autorizado, com medições de qualidade, custo e isolamento.

## Fontes técnicas

Foram consultados os guias de [FastAPI](https://fastapi.tiangolo.com/release-notes/), [SQLAlchemy](https://docs.sqlalchemy.org/en/21/changelog/migration_21.html), [Psycopg assíncrono](https://www.psycopg.org/psycopg3/docs/advanced/async.html), [Alembic](https://alembic.sqlalchemy.org/en/latest/autogenerate.html), [React](https://react.dev/blog/2024/04/25/react-19-upgrade-guide), [Vite](https://vite.dev/guide/migration), [Tailwind](https://tailwindcss.com/docs/installation/using-vite), [OWASP para sessões](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) e [uploads](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html). O catálogo e os contratos seguem [Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra), [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol), [Responses](https://developers.openai.com/api/docs/guides/streaming-responses), [Code Interpreter](https://developers.openai.com/api/docs/guides/tools-code-interpreter), [function calling](https://developers.openai.com/api/docs/guides/function-calling) e [estado da conversa](https://developers.openai.com/api/docs/guides/conversation-state).
