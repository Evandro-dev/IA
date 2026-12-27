# Modernização da plataforma IA · registro histórico até a versão 0002

> Para a operação atual, consulte o [relatório de continuidade](CONTINUIDADE.md) e a [arquitetura](ARQUITETURA.md). Os números e pendências abaixo documentam a primeira fase. Docker, memória, navegação e armazenamento evoluíram desde então. A remoção posterior das funções musicais foi mantida.

**26 de dezembro de 2026 · Windows 11 · PowerShell**

O projeto pode ser executado localmente com a OpenAI desligada. O caminho validado usa PostgreSQL e Redis locais, a API FastAPI, o frontend compilado e a fila do worker. As integrações externas foram exercitadas com respostas controladas. Na primeira fase ficaram pendentes o Docker e a homologação com a conta OpenAI.

- [Como iniciar, criar a primeira conta e parar os serviços](../README.md)
- [Arquitetura, ADRs, contratos, custos, segurança e recuperação](ARQUITETURA.md)
- [Dependências antes e depois, avisos e limites de atualização](DEPENDENCIAS.md)
- [Comandos do backend](../backend/README.md) e [comandos do frontend](../frontend/README.md)

## Diagnóstico inicial

O levantamento partiu da árvore de trabalho existente, com 36 entradas modificadas, 168 exclusões e 13 entradas novas na apresentação resumida do Git. A referência inclui alterações locais ainda não registradas em commit. Foram lidos 563 arquivos do projeto, incluindo fontes, configuração, manifests, locks e documentação. Dependências instaladas, artefatos binários, pesos locais, segredos e metadados do Git ficaram fora da leitura de código. Não havia AGENTS.md no projeto. Cópias de trabalho locais para comparação ficaram em `.tools`, fora do Git.

| Área | Evidência antes da intervenção | Consequência |
| --- | --- | --- |
| Frontend | HTML com Vite, 299 arquivos TypeScript e 27 folhas de estilo. React ainda ausente. Um CSS passava de mil linhas. | Estilo e estado distribuídos entre seletores, callbacks, variáveis globais e módulos com dependências circulares. |
| Tipos e DOM | 1.083 ocorrências de LegacyAny, 47 de innerHTML, 84 de addEventListener e 18 de removeEventListener. | Contratos frágeis, risco de HTML ativo e de ouvintes sem liberação. As contagens estáticas não provam exploração nem vazamento. |
| Dependências internas | Ciclos entre seleção e ingestão de arquivos, controles de envio e cancelamento, renderização de código e utilitários do DOM. | Alterar uma função podia inicializar partes independentes da interface. |
| Backend | 222 arquivos Python, 219 em app, numerosos diretórios de uma função e fluxos de resposta e continuação repetidos. | Responsabilidades dispersas. Regras de estrutura incentivavam mais arquivos sem assegurar isolamento. |
| Contratos e dados | Clientes de autenticação e conversas sem implementação equivalente no servidor. Modelos de persistência desconectados. SQLAlchemy, Psycopg e multipart sem declaração adequada. | Não havia um caminho reproduzível de sessão, persistência e recuperação entre interface e API. |
| Borda HTTP | Texto do usuário na URL de streaming, recursos remotos sem verificação de proprietário, confiança ampla em proxy, detalhes de exceção em respostas. | Risco de exposição em logs, operações indevidas e divulgação de informação interna. |
| Recursos | Fila de eventos sem limite, cliente HTTP manual em paralelo ao SDK, regras de cache, expiração e limpeza dispersas. | Pressão de memória, duplicação de tratamento de falhas e risco de arquivos órfãos. |
| Serviços externos | OpenAI, políticas semânticas locais, APIs de voz do navegador e referência a animação em lottie.host. Nenhum carregador de bibliotecas via CDN ativo identificado. | Era necessário distinguir execução local, comunicação remota e dependências visuais. |

### Ordem e decisões

1. O inventário e a revisão de riscos precederam as alterações. A sequência planejada foi estabilizar o ambiente, validar a base, separar responsabilidades, persistir os fluxos e testar de ponta a ponta.
2. Conferi versões nos registros [npm](https://www.npmjs.com/), [PyPI](https://pypi.org/), [Node](https://nodejs.org/dist/index.json) e [Python](https://www.python.org/downloads/). Após atualizar as ferramentas, dependências e contratos iniciais, passaram 55 testes Python e nove testes da interface, antes da reestruturação.
3. Mantive FastAPI, Python, TypeScript e Vite. Adotei um backend modular e uma interface React por funcionalidade. Defini o modelo de propriedade e os contratos de persistência junto com a autenticação, pois a autorização depende dessas relações. A integração dos serviços e a aferição do esquema vieram depois.
4. A falha de inicialização do Docker exigiu servidores portáteis isolados para executar os testes reais de banco e cache. Após a infraestrutura, concluí o adaptador OpenAI, a fila, os limites, a revisão de recursos, os testes e as correções.
5. Atualizei a documentação e conferi os locks, as auditorias, o contrato, a restauração e os arquivos pendentes. O trabalho permaneceu local. Nenhum banco ou volume foi apagado e não houve commit, reset, push ou publicação.

## Resultado por nível de evidência

| Situação | Entrega e alcance |
| --- | --- |
| Implementado e exercitado localmente | Login, sessão e logout, CSRF, isolamento de recursos, preferências, memória explícita, projetos, conversas, persistência, Redis, fila, aprovação, cancelamento, retomada, auditoria, worker, builds e navegador. A cobertura varia por recurso. |
| Implementado e exercitado com provedor simulado | Uso do SDK assíncrono, eventos SSE, contratos de anexos, partes ordenadas, download, resposta, saldo insuficiente, consumo, containers e exclusão. Sem uso de chave real. |
| Implementado com validação parcial | Busca web, busca em arquivos, geração de imagens, Code Interpreter, continuidade de contexto, artefatos, ditado e perfis Docker. A disponibilidade por conta, a voz no dispositivo e a execução das imagens precisam de homologação. |
| Preparado arquiteturalmente | Funções estruturadas, seleção controlada de ferramentas, integração futura com MCP, executor isolado, checkpoints e provedores adicionais. A fila já executa duas tarefas locais e a limpeza interna. |
| Pendente | Planejador de várias etapas, automação de navegador, execução de comandos no host ou sandbox própria, edição autônoma de projetos, agentes especializados e operação em produção. |

### Estrutura resultante

```text
IA/
├─ backend/
│  ├─ app/
│  │  ├─ api/             transporte, autorização de recursos e erros
│  │  ├─ domain/          contratos tipados e validação
│  │  ├─ services/        execução de turnos, eventos e registros
│  │  ├─ infra/           SQLAlchemy, clientes e ciclo de vida
│  │  ├─ ai/              catálogo, Responses, arquivos e metadados
│  │  ├─ policies/        classificação, avaliação e exemplos
│  │  └─ main.py, auth.py, config.py, manage.py, worker.py
│  ├─ migrations/         esquema Alembic 0001 e 0002
│  ├─ tests/              unidade, contratos, integração e navegador
│  └─ pyproject.toml, uv.lock, requirements*.txt
├─ frontend/
│  ├─ src/
│  │  ├─ app/             sessão, login e composição
│  │  ├─ features/        espaço de trabalho, conversa e utilitários de música
│  │  ├─ shared/          HTTP, SSE, diálogo, segurança e armazenamento
│  │  └─ main.tsx, styles.css
│  ├─ e2e/                Playwright e fluxo integrado
│  └─ package.json, package-lock.json, tsconfig.json e configurações
├─ ops/                   inicialização, PostgreSQL e secrets do Compose
├─ docs/                  decisões, inventário e relatório
└─ compose.yaml, Dockerfile, .dockerignore, README.md
```

A aplicação passou a ter 64 fontes Python em `backend/app` e 34 arquivos em `frontend/src`. O teste que exigia fragmentação por diretório deu lugar a testes de importação, exportações e limites de dependência. Contratos e invariantes ficam em modelos validados, operações transacionais e funções de transição de estado. No React, o estado de tela usa hooks e o compositor expõe uma assinatura explícita. O SDK fica no servidor.

## Tecnologias e substituições

A [comparação integral de pacotes](DEPENDENCIAS.md) inclui as dependências diretas, transitivas, opcionais, de teste e removidas, com versões e exceções de compatibilidade. Os locks são as referências de instalação. O quadro destaca alterações que exigiram decisões de projeto.

| Componente | Antes | Adotado | Motivo |
| --- | --- | --- | --- |
| Node e npm | 26.15.1 e 11.21.3 | 26.15.1 e 12.2.3 | Node estável mantido. npm isolado na pasta de ferramentas. |
| Python e pip | Python 3.13 do Windows, pip 26.1.2 e ambiente raiz 3.14.2 sem executável válido | 3.15.3 e 26.3.1 | Ambiente próprio em backend/.venv. O ambiente anterior foi preservado. |
| Resolução Python | requirements avulso | uv 0.14.0, pyproject e uv.lock | Separar produção, desenvolvimento e modelos opcionais. Exportações pip com hashes. |
| FastAPI, Starlette, Uvicorn | 0.129.0, 0.52.1, 0.40.0 | 0.168.5, 1.11.2, 0.58.0 | Atualização da camada ASGI, lifespan, transporte e testes. |
| Pydantic e Settings | 2.12.5 e 2.12.0 | 2.14.4 e 2.16.4 | Configuração tipada, validação e valores secretos. |
| SDK OpenAI e HTTP | 2.21.0 e HTTPX 0.28.1, código aiohttp paralelo | 3.76.1 e HTTPX2 2.18.2 | Um cliente assíncrono, suporte ao transporte simulado e fechamento no lifespan. |
| Dados | Integração incompleta | PostgreSQL 19.0, SQLAlchemy 2.1.10, Alembic 1.20.1, Psycopg 3.3.11 | Transações, pooling, migrações e fila com bloqueios por linha. |
| Cache e segurança | Sem integração equivalente | Redis 8.12.2, redis-py 8.2.1, Argon2-cffi 25.1.0, python-multipart 0.0.37 | Contadores atômicos, senhas e uploads autenticados. |
| Classificador | Sentence Transformers 5.5.1, Torch 2.12.0 | 6.3.0 e 2.16.0 opcionais | Processamento local sem tornar o modelo neural obrigatório. |
| React, DOM e Tailwind | HTML e CSS próprios | React e React DOM 19.3.1, Tailwind 4.3.5 | Renderização declarativa e uma única entrada de estilo com temas. |
| TypeScript e Vite | 6.0.3 e 8.0.16 | 7.1.2 no build, 8.4.6 | Tipagem estrita e compilação com plugins React e Tailwind. |
| Markdown | markdown-it 14.2.0, tipos e DOMPurify 3.4.11 | react-markdown 10.1.0 e remark-gfm 4.0.1 | Renderizar nós React, ignorar HTML bruto, filtrar destinos e bloquear imagens externas na mensagem. |
| HTTP, validação e SSE | Axios 1.18.0, Zod 4.4.3, parser manual | Axios 1.23.0, Zod 4.6.7, eventsource-parser 4.1.3 | Validar respostas em execução, limitar buffer e suportar POST em stream com fetch. |
| Qualidade | Ruff 0.15.16, ESLint 10.5.0, Vitest 4.1.9, Playwright 1.61.0 | Ruff 0.17.8, ty 1.5.0, pip-audit 2.10.1, ESLint 10.17.0, Vitest 5.1.2, Playwright 1.66.1 | Verificação estática, auditoria, testes unitários e de navegador. |

**Compatibilidade.** O compilador oficial 7.1.2 está instalado pelo alias `ts7`. O typescript-eslint 8.77.0 aceita a API JavaScript de TypeScript >=4.8.4 e <6.1.0. Remover 6.0.3 agora pode quebrar o lint. Unificar quando o intervalo suportado mudar. As restrições de mpmath, tokenizers, CUDA, pacotes empacotados pelo Tailwind e demais transitivos constam no [anexo de versões](DEPENDENCIAS.md#limites-de-atualização). Não foi necessário ignorar conflitos de pares.

**Docker Desktop.** A instalação global permaneceu em 4.96.3, com cliente 29.9.2 e Compose 5.6.1. As [notas de versão do Desktop](https://docs.docker.com/desktop/release-notes/) consultadas indicavam 4.103.0, Engine 29.10.2 e Compose 5.8.1. Atualizar afeta outros projetos e exige revisão do ambiente. A falha de inicialização do backend WSL 2 foi `HCS_E_HYPERV_NOT_INSTALLED`. Uma atualização de versão, por si só, não comprova que a virtualização ficará disponível. A configuração do Windows foi preservada.

### Escolhas de arquitetura

- O CRUD simples usa dependências do FastAPI e sessões curtas. Operações com vários efeitos têm serviços separados. Não foi necessário outro backend, ORM paralelo ou repositório genérico.
- Uma página com diálogos nativos, formulários pequenos, hooks e dados por sessão não justificou roteador, store global adicional ou cache de consultas. Um editor, terminal, comparação visual de código e virtualização de listas dependem do futuro workspace e de medição de volume. Os ícones são componentes Lucide locais.
- Os esquemas Zod conferem inclusive os eventos de stream. O OpenAPI cobre as rotas HTTP e ainda tem respostas dinâmicas. Gerar tipos estáticos agora deixaria lacunas nos eventos e nas respostas desses endpoints. Completar os schemas antes de incorporar geração e comparação no pipeline.
- PostgreSQL mantém fila, sessões, histórico e aprovações na mesma fronteira transacional. Redis mantém apenas estado temporário. Não se usa Pub/Sub como garantia de entrega. A avaliação local não justificou pgvector nem cache semântico compartilhado entre usuários.

## Alterações nos contratos e na interface

O frontend foi migrado junto com a API. Clientes externos precisam adotar os endpoints abaixo, autenticar com cookie e enviar Origin e X-CSRF-Token nas escritas autenticadas. IDs locais pertencem ao usuário. Não há redirecionamento automático das rotas antigas.

| Fluxo anterior | Contrato atual |
| --- | --- |
| GET /api/ai/stream e continuação separada | POST /api/v1/conversations/{id}/responses com JSON, request_id e SSE. Continuação controlada no servidor. |
| /api/ai/conversation | POST /api/v1/conversations com remote_thread opcional. |
| /files/upload e /uploads* | POST /api/v1/files com multipart. O servidor cuida da divisão e da conclusão no SDK. |
| /containers* | /api/v1/containers com verificação de propriedade, associação de arquivos e sincronização explícita. |
| /api/ai/policy* | /api/v1/admin/policies para administradores. |
| /api/dev/ai/health | /health/live, /health/ready e /api/v1/capabilities para a sessão. |

Os 40 métodos documentados em 29 caminhos estão descritos na [referência de rotas](ARQUITETURA.md#contrato). O contrato em JSON é disponibilizado em desenvolvimento. Os antigos objetos globais do navegador deixaram de ser uma API pública da interface.

O compositor central, o título, a paleta, os três modos, a colagem de trechos, o envio múltiplo, o ditado, a interrupção, os blocos de código, as fontes e os downloads têm equivalentes em React. A galeria permite percorrer anexos com setas ou botões, ampliar imagens e inspecionar texto. As prévias limitam leitura a 50.000 bytes de texto ou 16 MiB por imagem. Documentos PDF e Word exigem leitor externo. Citações ficam agrupadas sob a mensagem. O ditado depende do serviço de voz do navegador, que pode transmitir áudio. Os antigos efeitos visuais e painéis não têm equivalência visual integral verificada.

## Segurança, dados e desempenho

- **Dependências.** A auditoria inicial do npm registrou 27 entradas, com 13 moderadas, 12 altas e duas críticas, em Vite e cross-spawn para a severidade crítica. O pip-audit retornou 62 avisos em 12 pacotes. Há identificadores repetidos e dependências indiretas. São unidades diferentes, sem evidência de exploração. A atualização de Vite, cross-spawn, Axios, Starlette e outras bibliotecas, junto com as substituições, eliminou os avisos detectados nas novas instalações verificadas. Os identificadores estão no [inventário](DEPENDENCIAS.md#segurança-das-dependências).
- **Acesso.** Senhas com Argon2id, sessão opaca com expiração e cookie HttpOnly, SameSite Strict e Secure em produção. Verificação da origem, CSRF, CORS e hosts explícitos, checagem de proprietário, barreira administrativa, limites por IP e usuário. O servidor recusa instruções de ferramenta arbitrárias do cliente.
- **Conteúdo e rede.** CSP, recusa de HTML ativo em Markdown, links filtrados, bloqueio de caminhos perigosos, tamanho, assinatura, extensão e tipo dos arquivos. A detecção de credenciais em texto é parcial. O projeto não executa comandos definidos pelo modelo. As instruções do sistema e a validação de ferramentas reduzem o risco de injeção de prompt sem eliminar esse risco.
- **Integridade.** Chaves estrangeiras, índices, transações, unicidade de request_id por usuário e uma execução ativa por conversa. A exclusão de projeto com vínculos é recusada. A exclusão de conversa remove mensagens e notas, desvincula execuções e agenda limpeza remota. Repetições são limitadas. A tarefa cancelada antes da primeira aprovação volta a aguardar autorização ao ser retomada.
- **Recursos.** Pools limitados e clientes compartilhados por processo. SSE sob demanda, cancelamento com fechamento do iterador e sinal de presença. O navegador cancela requisições, desfaz URLs temporárias e limpa temporizadores. Envios acima de 8 MiB são divididos no servidor. A cópia remota pode sobreviver a uma falha de comunicação. Acompanhe tarefas de limpeza e expiração.
- **Estado temporário.** Redis usa namespace versionado e TTL. O cache local de classificação tem inicialização serializada, invalidação por modificação do feedback e limite de amostras. Os prompts e respostas privados não são compartilhados por cache. Não há promessa de redução de custos.
- **Interface.** Atualizações do texto recebido são agrupadas por quadro de animação. O Markdown é carregado sob demanda. A primeira compilação React concentrava 570,39 kB de JavaScript. A final inicia com 410,36 kB, redução de cerca de 28% nessa etapa, e carrega 166,53 kB ao abrir mensagens. CSS de 15,03 kB. São tamanhos de build sem compressão. Não houve benchmark de latência, carga ou memória em produção.
- **Operação.** Logs estruturados com rota lógica, status, duração e IDs. Saúde e prontidão são separadas. A administração acompanha tarefas, presença do worker, consumo e custo estimado. Não foi instalado coletor OpenTelemetry. Os logs locais e o banco contêm metadados operacionais e exigem proteção.

## OpenAI e agentes

Seguindo o [catálogo da OpenAI](https://developers.openai.com/api/docs/models), defini [GPT-6.3 Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra) como padrão para Smart Mode e Deep Thinking, com esforço médio e alto. O Turbo Chat usa [GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) com esforço baixo. A decisão de usar Sol no modo rápido foi técnica, para equilibrar custo e capacidade. Modelos, preços e esforços ficam em [catalog.py](../backend/app/ai/catalog.py). O usuário seleciona o modo. Não há chamada extra de IA para classificá-lo.

A integração utiliza Responses API, streaming, arquivos, uploads em partes, containers, histórico por resposta anterior ou conversa remota e ferramentas habilitadas pelo servidor. A aplicação inicia com `OPENAI_ENABLED=false`. Ao ativar o provedor, o fluxo usa `store=true` e pode transmitir o texto e os arquivos selecionados. A memória explícita fica local e não entra automaticamente no prompt. Avaliar retenção e permissões antes do uso real.

Os limites iniciais são 90 segundos, 4.096 tokens de saída, três usos de ferramenta por resposta e 20 chamadas de geração por sessão. O SDK não repete requisições automaticamente. Há no máximo uma nova tentativa de recuperação de contexto perdido ou continuação opcional de código. As estimativas usam tokens declarados pelo provedor, incluindo cache quando disponível. Armazenamento, ferramentas, imagens, contextos longos e respostas sem uso informado podem gerar diferenças. O limite por sessão não equivale a um teto financeiro. O fechamento local do stream não garante cancelamento da cobrança.

O worker executa avaliação do classificador e sugestão de ferramentas mediante aprovação. A limpeza interna tem fila própria por tipo de tarefa. Reserva com SKIP LOCKED, concessão temporária, tentativas limitadas, eventos e rejeição de resultados tardios fornecem a base para futuras execuções. Retomar refaz o trabalho local. Ainda faltam um registro de ferramentas autorizadas por ação, checkpoints de várias etapas, workspaces isolados, limites de subprocessos e testes de isolamento para agentes que alterem arquivos. O [ADR de agentes](ARQUITETURA.md#adr-004--modelos-e-evolução-dos-agentes) detalha as condições de execução. O Agents SDK e MCP ficam para quando houver um executor e ferramentas autorizados.
