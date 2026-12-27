# IA

Plataforma local com conversas privadas, memória por conta, projeto e conversa, anexos persistentes e tarefas. O Compose de desenvolvimento usa **Mock local**. O servidor não inicializa o cliente da OpenAI nesse modo. [Acompanhamento das 34 seções e validações](docs/CONTINUIDADE.md).

## Usar a aplicação no Docker Desktop

Abra [a aplicação](http://localhost:8000) e entre com sua conta. Para iniciar ou atualizar a instalação, use os comandos da seção [Docker Compose](#docker-compose). A barra lateral reúne projetos, histórico, tarefas e biblioteca. O menu do perfil abre as configurações de conta e segurança. Consulte o [guia de identidade, convites e navegação](docs/IDENTIDADE.md).

- Novo chat abre `/`. O primeiro envio aceito cria a URL privada `/c/{uuid}`. Reabra pelo histórico ou com o link na mesma conta. Use Ctrl+K ou ⌘K para pesquisar conversas. Na busca, filtre por estado ou projeto.
- Em Memória salve a chave `idioma` com o valor `português brasileiro`. Envie `/contexto idioma` para conferir a recuperação. A chave mais específica prevalece. Use `sempre_` no início da chave para recuperar uma preferência sem termos em comum, dentro do orçamento.
- Use `/lento` para interromper uma resposta, `/artefato` para experimentar um arquivo, `/fontes` ou `/codigo` para exemplos simulados e `/erro`, `/saldo` ou `/timeout` para testar falhas. O mock não consulta sites, executa código ou calcula consumo real.
- Abra a Biblioteca para reutilizar um arquivo. Em Configurações → Armazenamento, consulte a cota e as pendências. Antes de excluir uma conversa, preserve os anexos desejados na biblioteca ou em um projeto. Anexos em edição ficam no navegador até o envio.
- Execute `py ops/backup.py` na raiz com o Compose ativo para gerar e verificar uma cópia consistente do banco e dos arquivos referenciados. Proteja `.tools/backup` como dado privado. Veja [recuperação](docs/ARQUITETURA.md#backup-e-recuperação).

## Ambiente portátil independente no Windows

A partir da raiz, use PowerShell. O Python e os binários portáteis que foram validados nesta máquina estão em diretórios locais ignorados pelo Git. O frontend compilado está em `frontend/dist`. O comando `start` prepara uma base de desenvolvimento independente em `.tools/development`, inicia PostgreSQL e Redis em loopback e aplica as migrations. Não reutilize a base histórica.

```powershell
$python = ".\backend\.venv\Scripts\python.exe"
& $python ops/local.py start
& $python ops/local.py user evandro --admin
& $python ops/local.py api
```

Na primeira execução, escolha e confirme a senha interativamente. Use de 15 a 256 caracteres. Nas seguintes, omita o comando `user`. Em outro terminal, a partir da raiz, inicie o worker.

```powershell
.\backend\.venv\Scripts\python.exe ops/local.py worker
```

Abra [a plataforma local](http://127.0.0.1:8000). Para parar, use Ctrl+C nos terminais do worker e da API e execute `.\backend\.venv\Scripts\python.exe ops/local.py stop`. O banco permanece no disco. Esse iniciador sempre define `OPENAI_ENABLED=false`.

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

O iniciador Windows procura [PostgreSQL 19.0 portátil da EDB](https://www.enterprisedb.com/download-postgresql-binaries) em `.tools/pgsql/bin` e a [compilação comunitária Redis 8.12.2 MSYS2](https://github.com/redis-windows/redis-windows/releases) em `.tools/Redis-8.12.2-Windows-x64-msys2`. Use esses binários apenas no desenvolvimento local. As portas são 55543 e 56580. Para usar servidores próprios, siga [as instruções da API](backend/README.md). O Docker usa a imagem oficial do Redis.

## Docker Compose

Requer engine Linux funcional. O arquivo da raiz `.env` não participa da aplicação. Forneça o arquivo de exemplo explicitamente ao Compose para impedir leitura automática desse arquivo antigo.

```powershell
py ops/provision.py
docker compose --env-file backend/.env.example config --quiet
docker compose --env-file backend/.env.example up --build -d --wait --wait-timeout 180
# Execute a linha seguinte apenas para criar a primeira conta em uma instalação nova.
docker compose --env-file backend/.env.example exec api python -m app.manage evandro --admin
```

Só a porta 8000 da API é publicada, em loopback. A interface é compilada num estágio Node e servida pela API. Os serviços são postgres, redis, migrate, api e worker. O Compose é um perfil local, com chaves geradas em `.secrets`. Preserve esses arquivos junto de backups protegidos. Gerar outras senhas não altera as credenciais de um volume já iniciado. Para pausar use `docker compose --env-file backend/.env.example stop --timeout 100`.

## Referências do projeto

- [Backend, testes e configuração](backend/README.md)
- [Interface React e desenvolvimento](frontend/README.md)
- [Arquitetura, operação, segurança e ADRs](docs/ARQUITETURA.md)
- [Relatório de modernização, resultados e pendências](docs/RELATORIO.md)
- [Inventário e auditoria de dependências](docs/DEPENDENCIAS.md)
