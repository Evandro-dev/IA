# Reproduzir a auditoria local de identidade

[Relatório da Fase 0](auth-mail-baseline.md) · PowerShell 5.1 no Windows · 27/12/2026

## Preparação

A partir da raiz deste computador, utilize Docker Desktop no modo Linux, o venv instalado no backend, as dependências do frontend e o Chromium do Playwright. As versões estão no relatório. Os comandos pressupõem a instalação auditada, com segredos de validação existentes e bases `ia` e `ia_test` já na revisão 0007. Para outro computador, consulte [instalação](../../README.md) e [preparação de testes](../../backend/README.md). Não inicialize ou migre um volume existente com essas instruções.

Abra um terminal temporário. O projeto principal é `ia`. Só o projeto `ia-validation` receberá tráfego sintético. O argumento explícito de ambiente evita que o Compose use o arquivo histórico da raiz. Não exiba valores do ambiente, a configuração expandida ou mensagens da caixa.

```powershell
Set-Location -LiteralPath 'C:\Users\Evandro\Documents\Projetos\Developer\IA'
$root = (Get-Location).Path
$env:Path = "$root\.tools\node_modules\.bin;$root\.tools\bin;$root\backend\.venv\Scripts;$env:Path"
$env:UV_PYTHON_INSTALL_DIR = "$root\.tools\python"
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:COMPOSE_PARALLEL_LIMIT = '1'
$env:IA_PILOT_ORIGIN = 'http://127.0.0.1:48081'
$base = @('compose','--env-file','backend/.env.example')
$test = $base + @('-p','ia-validation','-f','compose.yaml','-f','ops/compose.test.yaml')
$pilot = $test + @('-f','ops/compose.mailpit.yaml')
git branch --show-current
git status --short --untracked-files=all
git diff --cached --stat
python -V
uv --version
node -v
npm.cmd -v
alembic --version
docker version --format '{{.Client.Version}} {{.Server.Version}}'
docker compose version
docker @base config --quiet
docker @pilot config --quiet
docker @base ps
docker @pilot ps
docker volume ls --filter name=ia
Get-PSDrive -Name C | Select-Object Name,Free
```

Confira os destinos. API principal em 8000, piloto em 48081, interface Mailpit em 48025, PostgreSQL de validação em 55484, Redis de validação em 56484. Portas limitadas a 127.0.0.1. O SMTP interno é `mailpit:1025`. Para a suíte Python o worker Docker de validação deve estar parado e o ambiente livre de outros testes. Na auditoria, só PostgreSQL e Redis já estavam ativos nesse projeto. Para retomar se estiverem parados, execute o bloco seguinte somente sobre volumes conhecidos.

```powershell
docker @test up -d --no-deps --wait postgres redis
if ($LASTEXITCODE) { throw 'Falha na infraestrutura isolada' }
docker @test exec -T postgres postgres --version
docker @test exec -T redis redis-server --version
docker @test exec -T postgres df -h /var/lib/postgresql
$env:DATABASE_URL = "postgresql+psycopg://ia:$(Get-Content -Raw .tools/validation/ia_password)@127.0.0.1:55484/ia_test"
$env:REDIS_URL = "redis://:$(Get-Content -Raw .tools/validation/redis_password)@127.0.0.1:56484/0"
$env:WORK_MODE = 'test'
$env:IA_INTEGRATION = '1'
$env:AI_PROVIDER = 'disabled'
$env:OPENAI_ENABLED = 'false'
```

## Verificações

Execute os lotes em sequência. Interrompa se uma verificação falhar, se a revisão for diferente ou se o destino divergir. O navegador usa 5173 para Playwright e 48080 para o fluxo com API. A auditoria de dependências consulta os registros públicos com metadados de pacotes. Não rode comandos de correção automática.

```powershell
Set-Location -LiteralPath "$root\backend"
alembic heads
alembic current
alembic check
ruff check
ruff format --check
ty check app tests
uv lock --check
uv sync --locked --check
python -m pip check
python -m unittest discover -s tests
pip-audit --local --progress-spinner off
Set-Location -LiteralPath "$root\frontend"
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run format:check
npm.cmd run test
npm.cmd run build
npm.cmd audit
$run = [guid]::NewGuid().ToString('N')
$env:PLAYWRIGHT_HTML_OUTPUT_DIR = "$root\.tools\$run-report"
npm.cmd run test:e2e -- --workers=1 "--output=../.tools/$run-results"
Set-Location -LiteralPath "$root\backend"
python -m tests.browser
Set-Location -LiteralPath $root
```

## Piloto local

Aqui `--no-deps` evita acionar o serviço de migração. O nome do projeto, os arquivos e a origem são essenciais. A aplicação atual usa sobreposição de Compose. Não há profile `dev-mail` neste checkout. O roteiro cria uma conta sintética a cada execução. A caixa recebe links ativos, trate-a como privada. Não reproduzir com destinatários reais.

```powershell
docker @pilot up -d --no-deps --build --wait --wait-timeout 180 mailpit api worker
if ($LASTEXITCODE) { throw 'Piloto indisponível' }
docker @pilot ps
docker @pilot port mailpit 8025
docker @pilot port api 8000
docker @pilot exec -T api alembic check
$origin = $env:IA_PILOT_ORIGIN
$opts = Invoke-RestMethod -Uri "$origin/api/v1/auth/options"
if ($opts.registration_mode -ne 'invite' -or $opts.providers.Count -ne 0) {
  throw 'Configuração diferente do piloto auditado'
}
Set-Location -LiteralPath "$root\frontend"
node e2e/pilot.ts
Set-Location -LiteralPath $root
(Invoke-RestMethod -Uri 'http://127.0.0.1:48025/api/v1/messages').total
```

A prova visual adicional repetiu o roteiro com instrumentação temporária do Playwright em memória. Usou tema escuro, movimento reduzido, viewport de 844 px de altura nas três larguras menores e 940 px nas demais. Antes de preencher o formulário, confira a ausência de senha, query e fragmento. Mascare o endereço da conta no Playwright. Meça `document.documentElement.scrollWidth - innerWidth` e compare `scrollWidth` e `clientWidth` do diálogo aberto. O piloto padrão não produz essas imagens. A captura manual dos estados e o teste automatizado têm evidências distintas.

Para triagem local, mantenha apenas contagens. Não publique logs brutos, HAR ou traces contendo provas.

```powershell
$events = docker @pilot logs --no-color --since 20m api worker mailpit 2>&1
$events.Count
($events | Where-Object { $_ -match 'verify#|authorization:|x-csrf-token:|set-cookie:|password=|\?code=|[?&]state=|Bearer ' }).Count
($events | Where-Object { $_ -match '[a-zA-Z0-9]+@example\.org' }).Count
Remove-Variable -Name events
```

## Cópia, restauração e parada

Confira espaço real no host e na VM. A cópia da instalação principal exige API e PostgreSQL principais ativos, com baixa atividade. Ela usa o bloqueio dos arquivos durante o snapshot e pode atrasar gravações. A restauração cria um novo banco no PostgreSQL de validação e uma pasta privada. Os serviços da aplicação não são apontados para a cópia. Não compartilhe a instalação de validação contendo dados restaurados. O script não cifra dumps e não inclui os segredos ou o volume de políticas. Preserve-os separadamente. Nunca envie backups ao Git.

```powershell
Set-Location -LiteralPath $root
# Principal para uma nova base de recuperação isolada
python -c "import sys; sys.path.insert(0,'ops'); import backup as b; b.drill(b.backup(b.COMPOSE))"
if ($LASTEXITCODE) { throw 'Não avançar com a migração' }
# Projeto isolado para outra base nova, incluindo objetos de teste
python ops/backup.py --test
if ($LASTEXITCODE) { throw 'Revisar integridade do ensaio' }
```

O script confere o catálogo, os caminhos, o conjunto de referências e cada objeto. Para a conferência adicional da Fase 0, enumerar `pg_tables` do esquema public e comparar a origem imediatamente antes do snapshot com o novo destino. Selecionar apenas contagens e resultados de comparação. Em cada tabela pequena, ordenar representações `to_jsonb(linha)::text`, agregar com quebras de linha, converter para UTF-8 e calcular SHA-256. Comparar em memória sem imprimir o conteúdo ou os hashes das linhas. Comparar também a revisão, o manifesto com os arquivos e a contagem de restrições não validadas. Uma gravação concorrente pode divergir da leitura prévia. Repetir em período estável ou usar o mesmo snapshot exportado para comparação. Para bases grandes, processar em lotes. A rotina padrão não executa a comparação adicional.

Ao encerrar o piloto, retorne ao estado inicial com os bancos de validação ativos. A caixa de e-mail é volátil. Se os serviços de teste estavam todos parados antes da sua execução, use também a segunda linha de parada comentada. Nunca remova volumes para concluir o ensaio.

```powershell
docker @pilot stop --timeout 100 worker api mailpit
# docker @test stop --timeout 100 postgres redis
docker @pilot ps
docker @base ps
```
