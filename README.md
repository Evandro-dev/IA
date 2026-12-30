# IA

Plataforma local com conversas privadas, memória por conta, projeto e conversa, anexos persistentes e tarefas. O Compose de desenvolvimento usa **Mock local**. O servidor não inicializa o cliente da OpenAI nesse modo. [Acompanhamento das 34 seções e validações](docs/CONTINUIDADE.md).

## Usar a aplicação no Docker Desktop

Abra [a aplicação](http://127.0.0.1:8000), clique em **Entrar** e use **Criar conta** para se cadastrar. Abra o link recebido no [Mailpit local](http://127.0.0.1:8025) no mesmo perfil do navegador. Use dados de teste. Essa caixa é compartilhada por quem tem acesso ao computador e não envia e-mails para fora. Para iniciar ou atualizar a instalação, use os comandos da seção [Docker Compose](#docker-compose). A barra lateral reúne projetos, histórico, tarefas e biblioteca. O menu do perfil abre as configurações de conta e segurança. Consulte o [guia de identidade e operação](backend/README.md#autenticação-e-navegação).

- Novo chat abre `/`. O primeiro envio aceito cria a URL privada `/c/{uuid}`. Reabra pelo histórico ou com o link na mesma conta. Use Ctrl+K ou ⌘K para pesquisar conversas. Na busca, filtre por estado ou projeto.
- Em Memória salve a chave `idioma` com o valor `português brasileiro`. Envie `/contexto idioma` para conferir a recuperação. A chave mais específica prevalece. Use `sempre_` no início da chave para recuperar uma preferência sem termos em comum, dentro do orçamento.
- Use `/lento` para interromper uma resposta, `/artefato` para experimentar um arquivo, `/fontes` ou `/codigo` para exemplos simulados e `/erro`, `/saldo` ou `/timeout` para testar falhas. O mock não consulta sites, executa código ou calcula consumo real.
- Abra a Biblioteca para reutilizar um arquivo. Em Configurações → Armazenamento, consulte a cota e as pendências. Antes de excluir uma conversa, preserve os anexos desejados na biblioteca ou em um projeto. Anexos em edição ficam no navegador até o envio.
- Execute `py ops/backup.py` na raiz com o Compose ativo para gerar e verificar uma cópia consistente do banco e dos arquivos referenciados. Proteja `.tools/backup` como dado privado. Veja [recuperação](docs/ARQUITETURA.md#backup-e-recuperação).

## Instalação reproduzível

Use Node 26.15.1, npm 12.2.3, uv 0.14.0 e Python 3.15.3. Em uma cópia nova, com Node e um Python de bootstrap instalados, os comandos abaixo instalam as ferramentas no projeto sem alterar o PATH permanente.

```powershell
py -m pip install --target .tools uv==0.14.0
npm.cmd install --prefix .tools npm@12.2.3 --no-fund --no-audit
$env:UV_PYTHON_INSTALL_DIR = "$PWD\.tools\python"
$env:Path = "$PWD\.tools\bin;$PWD\.tools\node_modules\.bin;$env:Path"
uv python install 3.15.3 --no-bin
uv sync --directory backend --locked
Set-Location frontend
npm.cmd ci
npm.cmd run build
Set-Location ..
```

Use `backend/.venv` como interpretador na IDE. O comando `uv sync --directory backend --locked` instala a aplicação e as ferramentas de desenvolvimento a partir de `backend/pyproject.toml` e `backend/uv.lock`. O Docker usa a [exportação de produção com hashes](backend/README.md#comandos-de-qualidade).

O Docker fornece o PostgreSQL e o Redis em rede privada. Para usar servidores próprios, consulte as [instruções da API](backend/README.md#configuração-independente).

## Docker Compose

Nesta estação, [o login com HTTPS](https://localhost:8443/login) usa a sobreposição `ops/compose.social.yaml`. A página na porta 8000 redireciona para o HTTPS. Para recriar a instalação mantendo o login social, siga o [perfil HTTPS](backend/README.md#operação-do-perfil-local-com-https). O exemplo abaixo inicia o perfil HTTP básico em instalações sem certificado.

Requer engine Linux funcional. O arquivo privado `backend/.env` centraliza os parâmetros configuráveis. A raiz do repositório dispensa um arquivo `.env`. O Compose recebe apenas as variáveis declaradas em `compose.yaml` e monta as credenciais dos serviços a partir de `.secrets`.

```powershell
py ops/provision.py
if (!(Test-Path -LiteralPath backend/.env)) { Copy-Item -LiteralPath backend/.env.example -Destination backend/.env }
docker compose --env-file backend/.env config --quiet
docker compose --env-file backend/.env up --build -d --wait --wait-timeout 180
# Opcional na primeira instalação, apenas para provisionar o administrador local.
docker compose --env-file backend/.env exec api python -m app.entrypoints.manage evandro --admin
```

As portas 8000 da aplicação e 8025 do Mailpit ficam em loopback. O SMTP é interno. A interface é compilada num estágio Node e servida pela API. Os serviços são postgres, redis, migrate, api, worker e mailpit. O Compose é um perfil local, com chaves geradas em `.secrets`. Preserve esses arquivos junto de backups protegidos. Gerar outras senhas não altera as credenciais de um volume já iniciado. Para pausar use `docker compose --env-file backend/.env stop --timeout 100`.

O Compose local usa cadastro público verificado. Para suspender novas inscrições, defina `REGISTRATION_ENABLED=false` ao criar os serviços. Os registros históricos do fluxo antigo continuam no PostgreSQL. A API real da OpenAI permanece desligada.

Em **Configurações → Conta → Excluir conta**, a confirmação encerra imediatamente as sessões e interrompe as tarefas. Há 30 dias para reativar a conta em **Entrar → Cancelar exclusão**. A última conta administradora ativa é protegida. Revise o procedimento de recuperação de backup antes de restaurar qualquer cópia.

## Referências do projeto

- [Backend, testes e configuração](backend/README.md)
- [Interface React e desenvolvimento](frontend/README.md)
- [Arquitetura, operação, segurança e ADRs](docs/ARQUITETURA.md)
- [Relatório de modernização, resultados e pendências](docs/RELATORIO.md)
- [Inventário e auditoria de dependências](docs/DEPENDENCIAS.md)
