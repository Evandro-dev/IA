# Orion Contract Auditor

Ferramenta de desenvolvimento para comparar as integrações com o provedor e o contrato entre FastAPI e o frontend. A auditoria é executada a partir da raiz do projeto e funciona offline após o provisionamento. O produto não importa a ferramenta. Não é preciso iniciar Docker, informar credenciais ou usar créditos.

## Preparação de uma cópia nova

Use Python 3.15.3, uv 0.14.0 e Node 26.15.1 com npm 12.2.3. Em uma cópia nova, instale as dependências pelos locks. `npm ci` recria `node_modules` na pasta indicada. Em ambientes existentes já provisionados, basta instalar o pacote isolado em `tools/contracts/generator`.

```powershell
uv sync --project backend --locked --no-build
npm ci --prefix frontend --ignore-scripts --no-fund --no-audit
npm ci --prefix tools/contracts/generator --ignore-scripts --no-fund --no-audit
```

O gerador `openapi-typescript` 7.13.0 tem seu próprio TypeScript 5.9.3 e lock. O projeto de verificação usa o TypeScript 7 do frontend. O bundle Vite e os manifests de produção ficam inalterados.

## Primeira execução no PowerShell

```powershell
$python = ".\backend\.venv\Scripts\python.exe"
& $python -B -m tools.contracts audit --offline
Start-Process .\.tools\contracts\reports\offline\report.html
```

A alternativa com uv é `uv run --project backend --frozen --no-sync python -B -m tools.contracts audit --offline`. No Linux, use `backend/.venv/bin/python` com os mesmos argumentos. As provas locais foram executadas em Windows e Linux x64.

| Comando | Resultado |
| --- | --- |
| `audit --offline` | Examina o checkout e produz JSON, Markdown e HTML. Retorna 0 quando consegue emitir o diagnóstico, inclusive com divergências. |
| `check --offline` | Faz as mesmas provas. Retorna 1 se encontrar bloqueios, inclusive os já conhecidos, e 0 quando as provas não detectam bloqueios. |
| `report --format json,md,html` | Renderiza a última execução salva, sem coletar ou executar testes. Aceita um subconjunto dos três formatos. |
| `generate --internal` | Substitui exclusivamente `frontend/contracts/orion.d.ts` a partir de `backend/tests/contracts/openapi.json`. Use após revisão do contrato do Orion. |
| `setup` | Obtém o arquivo fixado do oasdiff para comparar candidatas. Verifica o SHA-256 também quando o arquivo já está no cache. |
| `sync --candidate` | Resolve o commit público de main, obtém a referência e imprime o SHA. Aceita `--commit` seguido do SHA completo em minúsculas. |

Falha de rede, integridade, formato, ambiente, cache ou execução da sonda retorna **2**. Verifique a mensagem local. Um relatório anterior pode continuar no disco e não representa uma tentativa interrompida. `audit`, `check` e `report` funcionam sempre offline. Os arquivos locais em `.tools/contracts/` já estão excluídos do Git. Não há serviço permanente nem agendamento.

## Comparar uma revisão

Apenas `setup` e `sync` usam rede, com curl e fontes públicas. Nenhum comando pede login. Faça a primeira coleta com conectividade, depois compare quantas vezes quiser offline. O exemplo fixa a revisão de 23 de dezembro como candidata histórica para reproduzir uma diferença conhecida. Para acompanhar novidades, use o SHA que `sync --candidate` imprimir.

```powershell
& $python -B -m tools.contracts setup
& $python -B -m tools.contracts sync --candidate
$sha = "62d7cac5fbb5ed2cc44ebe113812ed4b490a18a4"
& $python -B -m tools.contracts sync --candidate --commit $sha
& $python -B -m tools.contracts audit --offline --candidate $sha
& $python -B -m tools.contracts check --offline --candidate $sha
& $python -B -m tools.contracts report --candidate $sha --format md,html
```

O sentido é referência aprovada → candidata. As candidatas ficam em `.tools/contracts/candidates/<sha>/` e as saídas em `.tools/contracts/reports/<sha>/`. Cada pasta de saída contém a última execução concluída para aquele alvo. O JSON separa `checks`, `evidence`, `safeguards` e `comparison.changes`. Dois registros podem se referir à mesma alteração quando há tanto um sinal do comparador quanto prova de uso pelo Orion. Observe `decision` e `field`.

- **block** indica violação reproduzida, operação utilizada removida, campo enviado que saiu do contrato ou novo obrigatório ausente em uma amostra.
- **review** indica necessidade de investigação, como conflito de fontes, mudança de nome em parâmetro de caminho, documentação alterada ou impacto sem prova de execução.
- **info** registra uso conferido, alteração informativa ou mudança sem consumidor identificado. Um enum de saída ampliado pode exigir testes adicionais de consumidores estritos.

## Contrato interno

O teste de referência do backend compara `create_app().openapi()` com a fotografia versionada. O auditor deriva os tipos dessa fotografia em memória e compara os bytes com `frontend/contracts/orion.d.ts`. Uma divergência impede a compilação do arquivo alterado e torna o `check` bloqueante. A declaração e a fotografia permanecem intactas. Para investigar diagnósticos completos, execute `node frontend/node_modules/ts7/bin/tsc --noEmit --project frontend/contracts/tsconfig.json`.

Os testes estáticos usam `import type` e verificam o sentido das atribuições. A leitura de arquivos pode projetar somente `id` e `name`. Os testes de execução usam exemplos do Pydantic, os schemas Zod do projeto e o JSON que o coordenador efetivamente enviaria. O servidor valida as requisições usando `FirstTurn` e `Turn`. As referências externas da OpenAI ficam no auditor.

O processo Node recebe permissão de leitura limitada, sem permissão de rede. A sonda importa os módulos reais com os aliases do frontend e substitui os transportes HTTP. O gerador de streaming e a conclusão do Orion usam repositórios substituídos em memória. A sonda entrega os bytes fragmentados ao leitor, testa a coordenação da conversa e retém apenas resultados estruturais. O identificador da requisição e os corpos das mensagens não entram no relatório.

## Evidências locais

A primeira auditoria mostrou cinco divergências e quatro pontos para revisão. As nove verificações passaram após as correções de 30/12/2026. Os resultados são locais, com transportes simulados. A referência externa aprovada permanece a mesma.

| Regra | Verificação de regressão | Resultado esperado |
| --- | --- | --- |
| OCA-001 | O SDK serializa mais de 8 MiB para [Files](https://developers.openai.com/api/reference/resources/files/methods/create). O destino observado é comparado ao OpenAPI e a `FileCreateParams`. | `user_data` em `POST /files`, bytes íntegros, leitura limitada por bloco, expiração remota de 24 h, falha e cancelamento propagados. A rota de [Uploads em partes](https://developers.openai.com/api/reference/resources/uploads/methods/create) deixou de ser usada. |
| OCA-002 | A preparação de documentos inclui arquivos da biblioteca, limite individual, soma e diferenças de um byte. | Cada documento tem menos de 50.000.000 bytes. A soma aceita exatamente 50.000.000 bytes. A aplicação conserva a cota configurável por tarefa. |
| OCA-003 | A resposta ASGI de download é comparada ao OpenAPI. | Binário com `application/octet-stream` e disposição como anexo. Erros continuam em JSON. |
| OCA-004 | Uma requisição com UUID inválido passa pelo handler de validação real. | O schema `Problem` declara `code` e `message`. Há 66 operações com a mesma descrição de erro. A amostra ASGI exercita uma delas. |
| OCA-005 | Pydantic e Zod recebem identidades com UUID válido, nulo ou ausente. O cliente também recebe UUID inválido e visitante. | Identidade autenticada exige UUID. Sessão de visitante admite `null`. |
| OCA-006 | O leitor SSE e o coordenador recebem sequências válidas, truncadas e duplicadas. | Uma abertura antes do conteúdo, uma conclusão e nenhuma mensagem extra. O leitor propaga erros e ignora eventos desconhecidos antes da conclusão. |
| OCA-007 | Compara os modos com as faixas Standard de [Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra) e [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) e os [preços da OpenAI](https://developers.openai.com/api/docs/pricing). | Acima de 272.000 tokens de entrada, aplica os fatores de 2 na entrada e de 1,5 na saída em toda a requisição. Inclui cache de 30 minutos. A estimativa exclui ferramentas e não substitui a fatura. |
| OCA-008 | Combina 30 MiB novos com 40 MiB da biblioteca. O teste de navegador também adiciona um byte a um arquivo no limite. | Na configuração padrão de 64 MiB, a interface recusa antes de enviar. O servidor faz a própria validação. |
| OCA-009 | A preparação recebe GIFs com um e dois quadros. O teste de domínio inclui extensão, tabela local, truncamento e dados extras. | Apenas o GIF estático chega ao envio simulado. A biblioteca conserva o arquivo original. A triagem estrutural para [entrada visual](https://developers.openai.com/api/docs/guides/images-vision) dispensa descompressão de pixels. |

O relatório também registra os 12 cenários do produtor, o cancelamento, a recusa, a recuperação antes do primeiro texto, os erros de quota, autenticação, limite de chamadas, indisponibilidade e timeout. Há provas específicas para JSON inválido, terminal ausente ou duplicado, evento desconhecido, recuperação pelo mesmo `request_id`, proteção da cópia local e envio sob demanda. A comparação de nomes de evento não cobre todas as formas possíveis de payload.

Em 30/12/2026, a [candidata 8485dc7](https://github.com/openai/openai-openapi/commit/8485dc76e807cb2a35b6aa1dee6843ae8f73286e) alterou exemplos e descrições ligados a Files. Quatro operações utilizadas alcançam essas alterações. A candidata permaneceu separada da referência aprovada. A comparação das propriedades enviadas considera o multipart de `POST /files`.

O [guia de arquivos](https://developers.openai.com/api/docs/guides/file-inputs) foi revisado em 30/12/2026. O limite de 50 MB por soma e a exigência de ficar abaixo de 50 MB por documento são uma regra manual, registrada em `audit.py`. O Orion interpreta MB em base decimal e MiB em base binária. Revisar o guia e as provas de fronteira quando o provedor atualizar limites. Fotos, arquivos de ferramentas e cotas de disco têm regras próprias.

O inventário encontrou 16 chamadas diretas e 85 operações HTTP internas. A sonda também confere o conteúdo multipart, propagação de falhas, cabeçalho de download e limite local. Reutiliza `backend/tests/test_contracts.py`, incluindo a compilação local de DDL e comparação das referências internas. Não executa SQL nem inicia o ciclo de vida do servidor.

## Referências, integridade e revisão

- [OpenAI OpenAPI](https://github.com/openai/openai-openapi/tree/832ebbf92bf305bd6f508eb6d6a0ef6cb7165233) em `references/` com [manifesto](references/manifest.json) e [licença MIT](references/LICENSE). A cópia JSON mantém os bytes oficiais. As regras específicas em `.gitattributes` preservam as terminações de linha. O checkout é a raiz de confiança do manifesto.
- [oasdiff 1.46.0](https://github.com/oasdiff/oasdiff/releases/tag/v1.46.0) com hashes do arquivo de distribuição fixados em `sources.py` para Windows e Linux, x64 e ARM64. A execução usa o binário extraído em diretório temporário a partir dos bytes verificados. Não procura um executável global. A resolução de referências externas fica desativada.
- A coleta usa HTTPS, tempo e tamanho limitados, com até 16 MiB para a especificação. O download da especificação e da licença recusa redirecionamentos. Somente o pacote do comparador admite até três redirecionamentos HTTPS, seguidos de validação do hash. A sonda recebe um ambiente mínimo de teste e bloqueia conexões de rede do Python. Os relatórios excluem corpos, prompts, cabeçalhos, credenciais e saída bruta de subprocessos.
- O verificador confere a estrutura necessária, dialeto, formato estrito, tamanho, licença, hash e ponteiros internos. A validação é parcial. Há limites de profundidade e tratamento de ciclos. A pasta candidata é publicada por renomeação após verificação. O hash da candidata serve para conferências futuras e não autentica sozinho o editor.
- **Promoção manual** exige revisão da procedência, licença, alterações alcançáveis, resultados e evidência local. Mediante aprovação explícita, usar os bytes conferidos da candidata, atualizar o estado do manifesto e preservar a versão anterior em revisão própria do Git. Repetir os testes e validar os hashes após checkout. Para reversão, revisar o conjunto anterior de especificação, licença e manifesto. A CLI não promove, altera o produto, abre PR ou faz commit.

## Mapa de manutenção

| Arquivos | Responsabilidade |
| --- | --- |
| `__main__.py`, `runtime.py` | Argumentos, códigos de saída, diretórios e execução isolada. |
| `sources.py`, `snapshots.py` | Coleta pública, licença, manifesto, limites e integridade. |
| `usage.py` | Inventário AST em `backend/app/ai`, associação de métodos a rotas e verificação de assinatura. Ao introduzir um método no SDK, revisar `ENDPOINTS`. |
| `probe.py`, `samples.py` | Subprocesso isolado, testes internos, simulações ASGI e transporte sintético do SDK. |
| `internal.py`, `generator/`, `frontend/contracts/` | Tipos derivados, verificação estática, Zod e sondas do leitor e do coordenador. |
| `exchange.py`, `streaming.py`, `provider.py` | Exemplos bidirecionais, fluxos sintéticos, inventário de eventos, estimativas e reuso de arquivos. |
| `coverage.py`, `ci.py` | Regras adicionais, controles e resumos de execução do GitHub Actions. |
| `audit.py`, `compare.py` | Regras, decisão de bloqueio, diferenças do oasdiff e alcance de referências nos dois documentos. |
| `report.py` | Núcleo JSON determinístico, Markdown, HTML local sem scripts e resumo do terminal. |

O inventário usa chamadas diretas de `client` e alguns casos dinâmicos. Aliases arbitrários e chamadas indiretas podem escapar. `signature.bind` confere a forma da chamada. As provas de envio cobrem os campos superiores observados no multipart de `POST /files` e no JSON de `POST /responses`. Uniões ambíguas, extensões, variantes e semântica de texto exigem revisão. A auditoria não certifica conformidade integral. Correções do produto e promoção de referências exigem revisão separada.

## GitHub Actions

Os jobs automáticos dependem das variáveis do repositório. Para suspender as execuções automáticas, defina a variável correspondente como `false`. A agenda e o disparo manual dependem da presença do arquivo do workflow na [branch padrão](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). A publicação em uma branch de trabalho permite validar por push sem alterar a branch padrão.

| Workflow | Condição | Efeito |
| --- | --- | --- |
| `contracts.yml` | `ORION_CONTRACT_CI=true` em push e PR nos caminhos previstos. O disparo manual usa Linux e Windows. | Verifica locks, formatação, tipagem, testes do auditor e `check`. Divergências confirmadas ou falhas nos controles bloqueiam o job. |
| `contract-watch.yml` | `ORION_CONTRACT_WATCH=true` na rotina diária às 06h17 UTC e nos pushes da branch `orion/auditor-contratos` que alterem o auditor, a ação composta ou o workflow. Também aceita disparo manual. | Sonda a revisão pública. Se houver mudança, compara a candidata e informa a revisão e a contagem de mudanças no resumo. Falhas operacionais retornam 2. |

O provisionamento usa a [ação oficial do uv](https://docs.astral.sh/uv/guides/integration/github/). As ações remotas estão fixadas por SHA, com `contents: read` e sem persistência das credenciais de checkout, conforme as [orientações de segurança do GitHub](https://docs.github.com/en/actions/reference/security/secure-use). O job Linux verifica o checkout com Gitleaks 8.30.1 e hash fixado antes da instalação. O scanner do índice rejeita arquivos privados rastreados. A consulta de metadados de commit usa o [token temporário de leitura do Actions](https://docs.github.com/en/actions/how-tos/security-for-github-actions/security-guides/use-github_token-in-workflows) somente no passo de monitoramento, por entrada padrão e sem redirecionamentos. Downloads da especificação, da licença e do comparador, sondas e execuções locais continuam sem credenciais. A falha de transporte identifica a etapa e os códigos HTTP e curl, sem registrar o conteúdo remoto. Os workflows escrevem apenas resumos, sem upload de relatórios, criação de issues, publicação ou promoção automática.

Para reproduzir os passos do executor, use `python -B -m tools.contracts.ci guard`, `python -B -m tools.contracts.ci check` e `python -B -m tools.contracts.ci watch`. Apenas o último consulta o GitHub. A verificação do índice exige uma cópia Git. Os resumos contêm a hora UTC da execução, enquanto os relatórios permanecem determinísticos.

## Testes e custo local

```powershell
& $python -B -m unittest discover -s tools/contracts/tests
.\backend\.venv\Scripts\ruff.exe check tools
.\backend\.venv\Scripts\ruff.exe format --check tools
.\backend\.venv\Scripts\ty.exe check tools/contracts --python backend/.venv --extra-search-path backend
```

A suíte é offline. Execute `setup` antes dela para incluir o teste com o binário real do comparador. Em Windows x64, `audit` e `check` produziram o mesmo JSON em 6,30–7,12 s com até 320 MiB. A comparação com a candidata de 30/12 levou 13,43 s com pico de 413 MiB. Medição por árvore de processos em Windows Job Object, com ambiente e cache provisionados. O consumo varia com a máquina e a especificação. A suíte Linux também foi executada em contêiner sem rede após provisionamento, com o comparador real verificado. O histórico das execuções remotas fica na aba Actions.
