# API, worker e persistência

Pacote `app` em Python 3.15.3. Execute nesta pasta. `uv sync --locked` prepara `backend/.venv` com todas as dependências do grupo `dev` e da aplicação. O Docker instala a exportação de produção `backend/requirements.txt` com verificação de hashes.

## Autenticação e navegação

O login legado continua aceitando o campo `username`. O cliente novo usa `identifier` com usuário ou e-mail verificado. O cadastro público é iniciado em `/register`. A prova de e-mail deve ser aberta no navegador em que a inscrição começou. O Compose usa Mailpit e Mock local. O registro em produção permanece fechado.

### Exclusão com prazo de 30 dias

A revisão 0012 adiciona `account_deletions`. Todas as rotas abaixo utilizam o prefixo `/api/v1`.

- `GET /me/deletion` informa o prazo e a restrição do último administrador. O servidor confere a restrição novamente durante a transação.
- `POST /auth/reauthenticate` com finalidade `deletion` renova a sessão. Para acesso somente social, confirme a identidade vinculada com a ação `verify_deletion`. Use o novo CSRF em `POST /me/deletion` com `{"confirmation":"EXCLUIR"}`.
- A resposta 202 fornece `due_at`. A conta fica bloqueada, as sessões são revogadas e tarefas interrompidas. Até o prazo, `POST /auth/deletion/cancel` recebe identificador e senha. Para contas sociais, conclua `cancel_deletion` em `POST /auth/social/cancel-deletion`. O cancelamento exige novo login.
- O worker processa vencimentos em etapas retomáveis. Uma falha de armazenamento ou do provedor remoto mantém a exclusão pendente. O registro de conclusão preserva UUID e dados de controle. O volume privado mantém marcadores em `.retired` para bloquear reativação durante restaurações.
- Uma cópia antiga ainda pode conter dados pessoais. Mantenha backups e marcadores sob acesso restrito. `python ops/backup.py` na raiz captura banco e objetos. `--test` usa apenas o projeto isolado. `drill` verifica os arquivos e reaplica marcadores em um novo banco isolado. Backups antigos sem origem exigem a origem explícita. Não promova uma restauração sem reconciliar os pedidos, cancelamentos e exclusões posteriores ao snapshot com o volume atual. Uma cópia anterior à 0012 com contas já apagadas fica bloqueada para revisão.

### Provedores opcionais

A sobreposição `ops/compose.social.yaml` usa HTTPS diretamente em [localhost:8443](https://localhost:8443). A porta 8000 redireciona a navegação e recusa a API por HTTP. Acesse o aplicativo pelo mesmo endereço em todas as etapas, inclusive ao voltar do Mailpit. O Compose padrão sem essa sobreposição continua disponível para desenvolvimento com HTTP e sem login social.

No desenvolvimento local, **Configurar** abre as instruções e o link oficial do provedor. O login só é oferecido após configurar as credenciais. Abra o console escolhido e registre o Orion como aplicativo Web com a URL exata de retorno. Para o GitHub escolha OAuth App. Para usar um endereço Outlook pessoal, habilite contas pessoais no registro Microsoft. Não utilize a senha de uma pessoa.

| Provedor | Arquivos | Caminho de retorno sob a origem HTTPS |
|---|---|---|
| [Google](https://developers.google.com/identity/openid-connect/openid-connect) | `google_client_id`, `google_client_secret` | `/api/v1/auth/oidc/google/callback` |
| [Microsoft](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow) | `microsoft_client_id`, `microsoft_client_secret`, `microsoft_tenant` opcional (UUID da organização ou `consumers`) | `/api/v1/auth/oidc/microsoft/callback` |
| [GitHub](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/authorizing-oauth-apps) | `github_client_id`, `github_client_secret` | `/api/v1/auth/oauth/github/callback` |

Na raiz, execute `.\backend\.venv\Scripts\python.exe ops/oauth.py google`, substituindo o último argumento por `microsoft` ou `github` conforme necessário. O assistente pergunta pelo ID e pelo valor do segredo do aplicativo no próprio terminal. Jamais os passe como argumentos. O diretório privado `.secrets/oauth` recebe um valor por arquivo e é montado apenas na API. O assistente se recusa a substituir arquivos existentes. Após confirmação, a API reinicia com o perfil HTTPS. `ops/oauth.py check` confere o início da autorização e a URL de retorno. A troca de código e o consentimento exigem uma sessão real no provedor.

#### Entrada e cadastro pelo provedor

**Entrar** e **Criar conta** seguem o mesmo retorno. O botão social informa sobre a criação de conta e o aceite dos documentos, disponíveis antes do clique. A interface envia `accepted_version` para o início da autorização somente com documentos disponíveis. O servidor guarda a versão válida no estado temporário e confere novamente a política de inscrição no retorno. A inscrição local por senha mantém seus próprios aceites e a prova de e-mail.

1. O servidor confere provedor, navegador, estado de uso único, PKCE e os dados do provedor. No OpenID Connect, verifica também assinatura, audiência, emissor e nonce. Após o provedor, o navegador abre `/login?oauth=return` com o fragmento da operação. O parâmetro fixo evita reutilizar uma cópia antiga de `/login`. O retorno não transporta dados do perfil nem provas no fragmento da URL. O servidor aplica `Cache-Control: no-store` ao HTML, aos erros e à API. O endereço de callback registrado no provedor permanece o mesmo.
2. A interface chama `POST /api/v1/auth/oidc/complete` uma vez com `mode=access`. Se o emissor e o identificador já estiverem vinculados, a sessão usa a conta ativa existente, inclusive ao vir de **Criar conta**. Os dados do perfil editado são preservados.
3. Para uma identidade nova, com inscrição aberta e aceite vigente, conta, perfil, vínculo, aceites e sessão são gravados juntos. A conta inicia sem senha local e sem privilégios de administração. Nome ausente recebe um valor editável. A falta de e-mail confiável permite acesso pelo provedor, sem definir um destino de recuperação.
4. Um e-mail verificado já ocupado gera conflito. Para preservar uma conta local, entre nela antes de escolher **Segurança e login → Vincular**. A instalação não combina contas pelo e-mail. Cadastros antigos que aguardam a prova de e-mail continuam podendo concluí-la.

Para novas contas, um endereço do [Google](https://developers.google.com/identity/sign-in/web/backend-auth) requer verificação e domínio Gmail ou Workspace. Um endereço externo usado no Google pode mudar de titular. O [Microsoft Entra](https://learn.microsoft.com/en-us/entra/identity-platform/id-token-claims-reference) não garante a posse do endereço via `email` ou `preferred_username`. O [GitHub](https://docs.github.com/en/rest/users/emails) exige endereço principal verificado. Não há importação de telefone ou permissões de contatos. Contas antigas preservam seus dados.

O Orion tolera até três segundos de adiantamento na emissão (`iat`) de um token OIDC. A validade inicial (`nbf`) e a expiração (`exp`) continuam estritas. A assinatura, o emissor, o destinatário e o nonce continuam obrigatórios. Veja a [especificação OpenID Connect](https://openid.net/specs/openid-connect-core-1_0.html#IDTokenValidation).

Ao investigar um retorno em `#provider-error`, procure `oauth callback rejected` nos registros da API. A categoria `invalid_state` indica uma tentativa expirada, já consumida ou sem correspondência neste navegador. `claim_iat` indica emissão inválida e pede conferir os relógios do host e do Docker. `invalid_client` pede conferir o registro do aplicativo. O evento informativo `issued_at_clock_skew` indica uma diferença tolerada. Reinicie o acesso numa única aba em vez de repetir o callback. Nunca compartilhe a URL de retorno, cookies ou a resposta do provedor.

Para a Microsoft o padrão é o [tenant de contas pessoais](https://learn.microsoft.com/en-us/dotnet/api/microsoft.identity.client.tenantprofile.tenantid). Um UUID organizacional limita o acesso ao tenant indicado.

### Operação do perfil local com HTTPS

A consulta inicial `GET /api/v1/auth/session?optional=true` devolve `200 null` para visitantes ou sessões vencidas e revogadas. A consulta obrigatória e os recursos privados continuam exigindo uma sessão válida. Se uma autorização expirar, inicie outra pelo botão de entrada.

#### Conta e sessões

- O lápis em **Conta** permite alterar o usuário após confirmação local ou pelo provedor da sessão. Novos nomes seguem o protótipo de 3 a 20 caracteres e o intervalo de 30 dias. Usuários anteriores continuam válidos até o titular optar por alterar. As datas acompanham o navegador, mantendo a coluna antiga no banco.
- **Segurança e login → Sessões ativas** exibe navegador e sistema aproximados para novas sessões, método, acesso atual, criação, atividade e vencimentos. A lista em `GET /me/security-events` limita a consulta aos 25 últimos eventos de segurança do titular. Os caminhos são relativos a `/api/v1`.
- `DELETE /me/sessions/{id}` exige sessão ativa e CSRF do titular. `DELETE /me/sessions` encerra todas as sessões. Com `keep_current=true`, preserva a sessão recém-confirmada. Ambas as operações em lote exigem nova autenticação para a finalidade de sessões e invalidam a autorização após o uso.
- `verify_username` e `verify_sessions` vinculam a confirmação social à sessão, à finalidade e à identidade cadastrada. A alteração efetiva exige uma ação explícita. As credenciais da sessão são rotacionadas. O provedor controla se solicitará nova senha.
- Uma mudança simultânea das famílias conhecidas de navegador e sistema no mesmo cookie encerra essa sessão e gera evento. Navegadores antigos sem rótulo completo e agentes desconhecidos não disparam essa regra. Alterações de versão isoladas são toleradas. São sinais aproximados, sujeitos a falsos positivos e falsificação. Não há identificação física garantida, rastreamento por IP ou geolocalização. Veja [OWASP sobre cookies](https://cheatsheetseries.owasp.org/cheatsheets/Cookie_Theft_Mitigation_Cheat_Sheet.html).

As referências públicas do [ChatGPT](https://help.openai.com/en/articles/4936824-changing-your-account-sign-in-method) e do [Manus](https://help.manus.im/en/articles/11712029-what-can-i-do-if-i-forget-my-password) descrevem entrada pelo provedor. O [gerenciamento de sessões do ChatGPT](https://help.openai.com/en/articles/20001257-managing-active-sessions-in-chatgpt) orientou a revisão de acessos. O cadastro direto e os critérios de segurança acima são decisões do Orion. Essas fontes não garantem a ausência de verificações adicionais em todo acesso.

#### Instalação local

Em uma nova instalação, prepare pastas privadas `.secrets/https` e `.secrets/oauth` com acesso limitado ao operador e ao sistema. Gere um certificado local com `.\backend\.venv\Scripts\python.exe ops/issue_localhost.py`. O script só aceita uma pasta vazia. Confirme o hash SHA-256 do arquivo `localhost.cer` e a identidade do emissor antes de confiar nesse certificado público para o usuário atual do Windows. O certificado dura 180 dias, tem apenas o nome `localhost` e não é uma autoridade certificadora. Nunca importe ou divulgue `server.key`. Para renovar, preserve a pasta anterior e emita outro certificado em uma pasta vazia. Retire a confiança do certificado antigo pelo gerenciador de certificados do usuário, conferindo a impressão digital exata.

```powershell
if (!(Test-Path -LiteralPath backend/.env)) { Copy-Item -LiteralPath backend/.env.example -Destination backend/.env }
$local = @('compose','--env-file','backend/.env','-p','ia','-f','compose.yaml','-f','ops/compose.social.yaml')
docker @local config --quiet
docker @local up -d --build --wait --wait-timeout 180
.\backend\.venv\Scripts\python.exe ops/oauth.py check
```

O perfil HTTPS é exclusivo da estação de desenvolvimento. A URL de cada callback deve começar por `https://localhost:8443`. Os clientes de API e servidores de desenvolvimento que apontavam diretamente para a porta 8000 precisam apontar para a origem HTTPS e usar as origens autorizadas.

O envio externo está adiado. Resend e Brevo são exercitados com transportes simulados. A caixa Mailpit serve para testes locais. Não publique o Compose de desenvolvimento.

## Configuração independente

Em uma instalação nova, copie `backend/.env.example` para `backend/.env` e preserve arquivos privados já configurados. O backend carrega o arquivo em UTF-8 e resolve `OBJECTS_DIR=data/objects` em relação a `backend/`, independentemente da pasta de execução. As listas `HOSTS`, `ORIGINS` e `OPENAI_VECTOR_STORE_IDS` usam JSON.

| Ambiente | Configuração |
|---|---|
| Compose local | O Compose interpola os limites de sessão, cadastro, verificação, exclusão, contexto, upload e armazenamento de `backend/.env`. O perfil fixa o mock, Mailpit e o volume privado. Os serviços recebem as conexões por `.secrets`. O perfil HTTPS carrega os provedores de `.secrets/oauth`. O arquivo privado fica fora da imagem. |
| Servidores próprios | Use um banco dedicado, um papel sem privilégios administrativos e um Redis privado autenticado. Descomente `DATABASE_URL` e `REDIS_URL` em `backend/.env` e substitua os exemplos. Codifique caracteres especiais das senhas nas URLs. O cadastro depende de SMTP ativo. |
| Teste e produção | Defina `WORK_MODE=test` ou `WORK_MODE=production` no processo para ignorar o arquivo de desenvolvimento. Forneça as conexões pelo processo ou por segredos montados. |

Valores explícitos do construtor têm prioridade, seguidos pelas variáveis do processo, arquivos de segredos e configurações locais. Defina `IA_SECRETS_DIR` no processo para indicar as pastas de segredos. Em produção, configure origens HTTPS explícitas, nomes de host e TLS no proxy. Impeça acesso direto ao servidor. Consulte as [instruções de inicialização](../README.md).

```powershell
uv run --locked alembic upgrade head
uv run --locked python -m app.entrypoints.manage evandro --admin
uv run --locked uvicorn app.entrypoints.main:app --loop asyncio:SelectorEventLoop --no-access-log --no-proxy-headers
```

Use `uv run --locked python -m app.entrypoints.worker` em outro terminal. O loop seletor é necessário no Windows com Psycopg assíncrono. Em Linux o Uvicorn pode usar o loop padrão.

## Estrutura interna

Consulte o [mapa da arquitetura do backend](ARCHITECTURE.md) para localizar os casos de uso, dependências, schemas, repositórios e testes de contrato.

## Comandos de qualidade

```powershell
uv lock --check
uv run --locked python -m compileall -q app
uv run --locked ruff check
uv run --locked ruff format --check
uv run --locked ty check app tests
uv run --locked pytest -q tests/test_architecture_integrity.py tests/test_contracts.py
uv run --locked pytest -q tests
uv run --locked pip-audit --local
uv run --locked alembic check
```

Para formatar, use `uv run --locked ruff format`. Ao alterar dependências, edite `pyproject.toml`, execute `uv lock`, sincronize o ambiente e regenere a exportação de produção. O teste compara as versões, os marcadores e os hashes do Docker com a resolução local, sem consultar a rede.

```powershell
uv sync --locked
uv export --locked --no-dev --no-emit-project --output-file requirements.txt
uv run --locked pytest -q tests/test_dependencies.py
```

### Integração e navegador

Use um banco exclusivo chamado `ia_test` e um Redis de testes. Esses testes criam contas, mensagens e tarefas sintéticas, consomem tarefas da fila e preservam dados de diagnóstico. Defina as URLs no processo conforme o [guia de validação](#reproduzir-a-validação-isolada-no-windows). O comando do navegador também requer o build do frontend e Chromium do Playwright. Ele abre 127.0.0.1 na porta 48080 temporariamente. O SDK recebe um transporte HTTP simulado e a aplicação não precisa de chave real.

```powershell
$env:WORK_MODE="test"
$env:OPENAI_ENABLED="false"
$env:AI_PROVIDER="disabled"
$env:IA_INTEGRATION="1"
uv run --locked alembic upgrade head
uv run --locked pytest -q tests
uv run --locked python -m tests.browser
```

### Provedor e políticas

- `OPENAI_ENABLED` requer `OPENAI_API_KEY` no servidor. Projeto e organização opcionais usam `OPENAI_PROJECT` e `OPENAI_ORGANIZATION_ID`. Chamadas reais requerem autorização e saldo.
- Web, código, imagens e continuação automática têm flags independentes no exemplo. Busca vetorial exige `OPENAI_VECTOR_STORE_IDS` e usuário administrador. O cliente não define modelos, servidores MCP ou instruções privilegiadas.
- O classificador usa hashing local. Para o modelo opcional, rode `uv sync --locked --extra semantic` e use `uv run --locked --extra semantic` nos comandos de execução. Defina `OPENAI_POLICY_EMBEDDING_BACKEND=sentence_transformers` e `OPENAI_POLICY_EMBEDDING_MODEL_PATH` para a pasta local que contém modules.json. Não há download automático de pesos.
- Consulte o contrato em [OpenAPI local](http://127.0.0.1:8000/openapi.json). Ele fica desativado em produção. Veja também [operações e segurança](../docs/ARQUITETURA.md).

## Mock e volume local

O Compose da raiz define `WORK_MODE=development`, `AI_PROVIDER=mock`, `OPENAI_ENABLED=false` e `OBJECTS_DIR=/srv/backend/data/objects`. O mock é recusado em produção ou com OpenAI habilitada. Para executar o servidor fora do Compose, escolha explicitamente o ambiente, o provedor e um diretório privado exclusivo se quiser a mesma retenção. `AI_PROVIDER=disabled` desliga os dois provedores. A configuração real exige o provedor `openai`, credencial no backend e liberação explícita de custos e ferramentas. Não inclua credenciais no arquivo de exemplo.

## Reproduzir a validação isolada no Windows

Os comandos seguintes partem da raiz do repositório com dependências instaladas e o frontend compilado. A instância `ia-validation` usa volumes e segredos separados. O serviço de demonstração usa o banco `ia` desse projeto. O executor Python só usa `ia_test`. Execute as baterias Python em sequência para evitar disputa pela fila. A simulação do SDK usa transporte em memória.

```powershell
py ops/provision.py --test
$compose = @('compose','--env-file','backend/.env.example','-p','ia-validation','-f','compose.yaml','-f','ops/compose.test.yaml')
docker @compose up -d --build --wait --wait-timeout 180
# Execute apenas na primeira inicialização de um volume de validação novo.
docker @compose exec -T postgres sh -c 'export PGPASSWORD=$(cat /run/secrets/postgres_password) && createdb -U postgres -O ia ia_test'
py ops/check_migrations.py
py ops/check_stack.py --sample
py ops/backup.py --test
```

Em um terminal temporário na raiz, configure as URLs de loopback para as portas dedicadas, sem gravá-las no repositório. Se a porta 15484 estiver reservada, defina `IA_TEST_POSTGRES_PORT` antes de iniciar o Compose e ajuste a URL de validação para a mesma porta.

```powershell
$env:DATABASE_URL="postgresql+psycopg://ia:$(Get-Content -Raw .tools/validation/ia_password)@127.0.0.1:15484/ia_test"
$env:REDIS_URL="redis://:$(Get-Content -Raw .tools/validation/redis_password)@127.0.0.1:56484/0"
$env:WORK_MODE="test"
$env:IA_INTEGRATION="1"
$env:OPENAI_ENABLED="false"
$env:AI_PROVIDER="disabled"
$env:PYTHONUTF8="1"
Set-Location backend
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\alembic.exe check
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe -m tests.browser
```

Ao terminar use `docker @compose stop --timeout 100` no primeiro terminal na raiz. O teste de reinício e amostragem usa a API em 48081 e o ensaio de recuperação cria outro banco isolado. Ambos preservam os dados de diagnóstico. Não use `down -v` nem a instância principal para exercitar exclusões.
