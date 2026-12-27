# Orion · Fase 7

**Acesso e regressão validados localmente.** O [índice](README.md) traz o escopo aprovado, pré-requisitos e comandos. Login, inscrição, recuperação, verificação e retorno do provedor reutilizam Dialog. A vitrine com ilustração SVG local apresenta histórico, projetos, memória, biblioteca, anexos e tarefas. Não avança sozinha. Aceita setas, botões, teclado e movimento reduzido. Desaparece na janela compacta. A composição preserva o tema, os componentes da aplicação e o arquivo central de tokens Tailwind.

A API segue os [contratos](contratos.md). /auth/options determina os métodos exibidos. Falha de configuração admite nova tentativa. /login avança localmente para senha sem consultar se o identificador existe. /register exige inscrição habilitada e aceite. /verify remove o fragmento da URL antes da confirmação. /forgot-password aceita somente o canal definido por quem controla a conta. O servidor impõe os limites independentemente do contador do navegador.

## Verificação final

| Camada | Resultado e evidência |
| --- | --- |
| Backend | 128 testes de unittest em 67,3 s com PostgreSQL e Redis isolados, sem falha nem teste ignorado. Inclui API, controle de acesso, alternativo, corridas, replay, credenciais, worker e integrações simuladas |
| Frontend | TypeScript, ESLint, Prettier e build aprovados. 14 testes Vitest e 32 Playwright aprovados, sem saltos |
| Qualidade Python | Ruff lint, ty, uv lock, uv sync em modo de verificação, pip check e Alembic check aprovados na 0011 |
| Formatação | Ruff 0.17.8 configurado para py315 propõe retirar parênteses de except em 11 arquivos com edições locais. Mantidas essas alterações. O check padrão continua pendente. Verificação adicional com alvo de formatação py313 passou em 127 arquivos. Runtime e configuração do projeto permanecem em 3.15 |
| Dependências | pip-audit local e npm audit sem vulnerabilidades conhecidas nas versões consultadas. Nenhum pacote de execução adicionado nesta fase |
| Fluxo integrado | Em backend, `python -m tests.browser` com build, API, fila, PostgreSQL, Redis e IA simulada passou. Cobriu memória, anexo, URL /c/{id}, histórico, rascunho, navegação, busca, cancelamento, artefato, remoção de dados de teste, aprovação, resultado e logout |
| Piloto | Chromium com API e worker Docker, caixa Mailpit e Mock local. Cadastro, prova de e-mail, entrada, edição de perfil, username e novo login, senha, dispositivos, armazenamento, recuperação e gestão do alternativo aprovados |
| Correio | Na conferência do piloto público, 13 mensagens na caixa local. A outbox acumulava 83 aceitas e 4 canceladas, zero pendentes. Triagem de 246 linhas recentes de log sem fragmentos de provas, cabeçalhos sensíveis, e-mail de teste ou parâmetros de segredo nos padrões verificados |

Na primeira bateria de Playwright, 26 passaram e 6 falharam, em três cenários repetidos por perfil. O formulário agora prioriza o campo de senha ao trocar de etapa. O contador usa o instante final e recalcula ao reativar a aba. O cenário de anexo esperava o login privado na navegação. Agora verifica “Minha conta” na ausência de perfil e exige que o login fique oculto. A suíte completa passou depois das correções.

O reforço ccdc855 introduziu durações mínimas nas respostas neutras de inscrição (450 ms), reenvio e recuperação (200 ms). A espera assíncrona ocorre depois do acesso ao banco. O teste de limite de origem usa uma chave temporária da própria fixture no Redis e confirma 429 antes da verificação de senha. Em 16 medições locais de recuperação, todas as respostas foram 202 com corpo uniforme. As medianas foram 221,2 ms para endereço sem login, 227,1 ms para canal alternativo verificado, 240,9 ms durante o intervalo e 232,3 ms para endereço desconhecido com pedido alternativo. Faixa total de 218,7 a 281,8 ms. Amostra de desenvolvimento com quatro repetições de test_neutral_time_floor_for_all_channels. Reavaliar sob carga antes de exposição pública. Latências acima do piso ainda podem variar.

## Inspeção visual e acessibilidade

36 capturas com dados sintéticos, tema escuro e movimento reduzido. Conferidas as larguras 320, 360, 390, 768, 1024 e 1440 px sem transbordamento horizontal. As amostras abaixo foram geradas pelo Playwright no piloto da 48081. Identificadores de conta estão mascarados. A exclusão pendente foi adiada por A-04.

| Tela | Desktop | Celular |
| --- | --- | --- |
| Login | [1440 px](capturas/login-1440.png) | [390 px](capturas/login-390.png) |
| Cadastro | [1440 px](capturas/cadastro-1440.png) | [390 px](capturas/cadastro-390.png) |
| Verificação | [1440 px](capturas/verificacao-1440.png) | [390 px](capturas/verificacao-390.png) |
| Recuperação | [1440 px](capturas/recuperacao-1440.png) | [390 px](capturas/recuperacao-390.png) |
| Conta | [1440 px](capturas/conta-1440.png) | [390 px](capturas/conta-390.png) |
| Segurança | [1440 px](capturas/seguranca-1440.png) | [390 px](capturas/seguranca-390.png) |

A primeira auditoria encontrou divergências de nome acessível em Pesquisa e Perfil no desktop. Corrigidos o texto acessível do atalho e a identificação das iniciais decorativas. A rodada final com axe-core 4.14.1 não detectou violações nas 12 verificações a 390 e 1440 px. Quatro telas de acesso no desktop ainda pedem revisão de contraste pelo fundo SVG. Em medição complementar no Chromium, com o preenchimento das letras transparente, foram amostrados os pixels de fundo nos retângulos das linhas de texto dos seis painéis a 1024 × 720 e 1440 × 940. A menor relação foi 5,98 para títulos e 10,67 para texto menor. A validação automática e por teclado não substitui testes com pessoas que usam leitores de tela.

## Banco, limites e recuo

O piloto público na 0011 foi copiado em `snapshot-20261227-234022-418e7f27` e restaurado em ia_recovery_cb54a640c749. A comparação de contagens e conteúdo conferiu 22 tabelas e 524 linhas, cinco objetos íntegros e nenhuma restrição inválida. O banco principal permaneceu na 0007 com uma conta. Nenhuma migração nova na Fase 7.

Com a mesma imagem, o roteiro `node e2e/pilot.ts` também passou no modo legado por convite, usando só compose.yaml, compose.test.yaml e compose.mailpit.yaml no projeto isolado. Depois desse ensaio, o snapshot final `snapshot-20261227-234140-86731af7` restaurado em ia_recovery_7eccfe728b97 conferiu 22 tabelas, 563 linhas e cinco objetos, sem divergência ou restrição inválida. Sem envio pendente. API, worker e Mailpit de validação foram parados. PostgreSQL e Redis de validação continuaram ativos. Os serviços da instalação principal não foram substituídos.

Em recuo, parar API, worker e caixa do projeto ia-validation conforme o índice, manter banco e objetos e usar somente um cliente compatível com a revisão. Não efetuar downgrade sobre dados novos. Não há ativação de serviço externo. A lista de bloqueio de senhas ainda é local e limitada. Credenciais de produção, DNS, validação jurídica, entrega externa, avaliação de abuso e política de exclusão permanecem sujeitos às decisões futuras.

## Arquivos desta fase

- `backend/app/services/identity/limits.py`
- `backend/app/api/registration.py`
- `backend/tests/test_public.py`
- `backend/tests/test_recovery.py`
- `frontend/src/shared/Dialog.tsx`
- `frontend/src/styles.css`
- `frontend/src/app/Login.tsx`
- `frontend/src/features/auth/AuthDialog.tsx`
- `frontend/src/features/auth/Showcase.tsx`
- `frontend/src/features/auth/Orbit.tsx`
- `frontend/src/features/auth/Access.tsx`
- `frontend/src/features/auth/Signup.tsx`
- `frontend/src/features/auth/Fields.tsx`
- `frontend/src/features/auth/Providers.tsx`
- `frontend/src/features/auth/options.ts`
- `frontend/src/features/auth/useCooldown.ts`
- `frontend/e2e/auth.spec.ts`
- `frontend/e2e/capture.ts`
- `frontend/e2e/pilot.ts`
- `frontend/src/features/sidebar/Sidebar.tsx`
- `frontend/src/features/sidebar/ProfileMenu.tsx`
- `frontend/e2e/workspace.spec.ts`
- `docs/orion/README.md`
- `docs/orion/capturas/login-390.png`
- `docs/orion/capturas/login-1440.png`
- `docs/orion/capturas/cadastro-390.png`
- `docs/orion/capturas/cadastro-1440.png`
- `docs/orion/capturas/verificacao-390.png`
- `docs/orion/capturas/verificacao-1440.png`
- `docs/orion/capturas/recuperacao-390.png`
- `docs/orion/capturas/recuperacao-1440.png`
- `docs/orion/capturas/conta-390.png`
- `docs/orion/capturas/conta-1440.png`
- `docs/orion/capturas/seguranca-390.png`
- `docs/orion/capturas/seguranca-1440.png`
- `docs/orion/fase-7.md`

[Decisões aprovadas](contratos.md) · [Ambiente PowerShell](../audits/auth-mail-powershell.md) · [Piloto local](fase-2.md). Sem remoções, integração externa, envio para destinatários reais, publicação ou migração do banco principal.
