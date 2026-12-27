# Orion · Identidade e correio local

A v1.5 consolidada substitui a leitura da v1.4 por autorização do proprietário. Este índice é a lista de acompanhamento do ciclo iniciado na auditoria de 27/12/2026. Os registros das fases anteriores descrevem o momento de cada ensaio. Os comandos abaixo correspondem ao piloto atual.

| Entrega | Estado | Evidência e limite |
| --- | --- | --- |
| 0 · Inventário, referência, banco, riscos | Validada e aprovada | [Auditoria](../audits/auth-mail-baseline.md) |
| 1 · Decisões A-01 a A-09 | Aprovadas no escopo local | [ADRs e API](contratos.md) |
| 2 · Inscrição, credenciais e login | Validada | [Etapas e compatibilidade](fase-2.md) |
| 3 · Recuperação | Validada | [Provas, alertas e sessões](fase-3.md) |
| 4 · Correio | SMTP local validado, HTTP e eventos simulados | [Outbox e limites](fase-4.md) |
| 5 · Identidades externas | Validada em simulação isolada | [Testes de contrato](fase-5.md) |
| 6 · Conta e dispositivos | Validada no piloto | [Gestão da conta](fase-6.md) |
| 6 · Exclusão e tombstones | Adiados por A-04 | Sem prazo, rota, worker ou alteração irreversível |
| 7 · Interface e regressão | Evidências no relatório da fase | [Testes e capturas](fase-7.md) |
| 8 · Homologação externa | Bloqueada por autorização | Domínio, DNS, credenciais, custos, provedores e entregabilidade |
| 9 · Ativação | Bloqueada por autorização | Termos e privacidade definitivos, política de retenção, suporte, monitoramento, análise de abuso e liberação |

MFA, passkeys, SMS e serviços pagos ficam fora desta entrega. A instalação principal permanece separada na revisão 0007. Estas instruções pressupõem o diretório de trabalho completo deste computador com modificações locais anteriores ao ciclo Orion. Os commits por fase registram os arquivos envolvidos. A base histórica do Git isoladamente não contém toda a aplicação moderna.

## Abrir a versão local validada

Em PowerShell, na instalação auditada com Docker Desktop em modo Linux, volumes existentes do projeto ia-validation, PostgreSQL já na 0011, Redis e segredos locais. Os pré-requisitos de ferramentas estão no [roteiro de preparação](../audits/auth-mail-powershell.md). Não apontar para o projeto ia. O perfil dev-mail é habilitado pelo último arquivo de sobreposição. Não há atualização automática de schema neste comando.

```powershell
Set-Location -LiteralPath 'C:\Users\Evandro\Documents\Projetos\Developer\IA'
$root = (Get-Location).Path
$env:Path = "$root\.tools\node_modules\.bin;$root\.tools\bin;$root\backend\.venv\Scripts;$env:Path"
$env:COMPOSE_PARALLEL_LIMIT = '1'
$env:IA_PILOT_ORIGIN = 'http://127.0.0.1:48081'
$orion = @('compose','--env-file','backend/.env.example','-p','ia-validation','-f','compose.yaml','-f','ops/compose.test.yaml','-f','ops/compose.mailpit.yaml','-f','ops/compose.orion.yaml','--profile','dev-mail')
docker @orion config --quiet
if ($LASTEXITCODE) { throw 'Configuração inválida' }
docker @orion up -d --no-deps --wait postgres redis
if ($LASTEXITCODE) { throw 'Infraestrutura indisponível' }
$revision = 'select version_num from alembic_version;' | docker @orion exec -T postgres sh -c 'PGPASSWORD=$(cat /run/secrets/ia_password) exec psql -XqAtw -U ia -d ia'
if ($LASTEXITCODE -or $revision -ne '0011') { throw 'Revisão incompatível. Não migrar automaticamente.' }
docker @orion up -d --no-deps --build --wait --wait-timeout 180 mailpit api worker
if ($LASTEXITCODE) { throw 'Falha ao iniciar o piloto' }
docker @orion ps
docker @orion exec -T api alembic check
$opts = Invoke-RestMethod -Uri "$env:IA_PILOT_ORIGIN/api/v1/auth/options"
if ($opts.registration_mode -ne 'public' -or $opts.providers.Count -ne 0) { throw 'Opções fora do piloto' }
```

Use [Entrar](http://127.0.0.1:48081/login) ou [Criar conta](http://127.0.0.1:48081/register) com dados sintéticos. Abra o link da [caixa Mailpit](http://127.0.0.1:48025) no mesmo navegador e perfil. O endereço 127.0.0.1 precisa permanecer igual. A caixa é efêmera e privada, contém provas ativas. A conversa usa o Mock local identificado na interface. A inscrição pública designa o modo sem convite do piloto em loopback.

## Testar e encerrar

Cada execução do navegador cria uma nova conta sintética persistente. A captura opcional usa axe-core instalado isoladamente em .tools. O relatório do navegador contém somente contagens e nomes de regras. Não exportar a caixa ou compartilhar traces com credenciais.

```powershell
Set-Location -LiteralPath "$root\frontend"
node e2e/pilot.ts
# Opcional, se a ferramenta local já estiver instalada
$env:ORION_CAPTURE = '1'
node e2e/pilot.ts
Remove-Item Env:ORION_CAPTURE
Set-Location -LiteralPath $root
docker @orion stop --timeout 100 worker api mailpit
```

Para repor apenas a ferramenta de auditoria, na raiz executar `npm.cmd install --prefix .tools/orion-a11y --ignore-scripts --no-fund --no-audit axe-core@4.14.1`. Os testes Python usam a base separada ia_test com IA desligada. Executar o bloco de variáveis da seção Preparação e o bloco Verificações do roteiro inicial, depois de parar o worker de validação. Usar a revisão 0011 aqui. As instruções antigas de convite correspondem ao cenário de compatibilidade, sem a sobreposição orion.

Para nova cópia do piloto, com API de validação ativa e sem escritas concorrentes, executar na raiz `python -c "import sys; sys.path.insert(0,'ops'); import backup as b; b.drill(b.backup(b.TEST))"`. O ensaio cria outra base de restauração e confere os arquivos. Preservar os segredos fora do Git e proteger a pasta privada .tools. Não substituir bases, apagar volumes ou conectar o worker à restauração.
