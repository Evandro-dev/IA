# Interface

O diálogo de acesso é compartilhado por entrada e cadastro. Em telas amplas, `Showcase.tsx` controla quatro slides com rotação de cinco segundos. As barras aceitam clique, setas do teclado, Home e End. A escolha manual pausa o avanço. A preferência de movimento reduzido desliga a animação. Telas estreitas ou baixas priorizam o formulário. Os [créditos das miniaturas](src/features/auth/showcase/images/README.md) ficam junto dos arquivos locais. A galeria não incorpora scripts ou vídeos remotos.

React 19, TypeScript estrito, Vite 8 e Tailwind 4. Execute nesta pasta com Node e npm indicados na raiz.

```powershell
npm.cmd ci
npm.cmd run dev
```

O perfil local de login externo serve a interface compilada diretamente pelo [servidor HTTPS](https://localhost:8443/login). O fluxo OAuth retorna para essa origem. O Vite com o proxy padrão usa o perfil HTTP básico do Compose e não compartilha sessões com o perfil HTTPS.

Acesse [Vite local](http://127.0.0.1:5173). Ele encaminha `/api` para `http://127.0.0.1:8000`. Para outro backend confiável configure `VITE_API_TARGET` antes da execução. Não coloque segredos em variáveis VITE. A sessão fica em cookie HttpOnly. O token CSRF permanece em memória.

```powershell
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run format:check
npm.cmd test
npm.cmd run test:coverage
npm.cmd run build
.\node_modules\.bin\playwright.cmd install chromium --only-shell
npm.cmd run test:e2e
npm.cmd audit
```

Use `npm.cmd run format` para formatar. Encerre o Vite antes do teste de navegador, que inicia seu próprio servidor. O teste fullstack é executado a partir de [backend](../backend/README.md).

- `src/main.tsx` cria o roteador. `src/app/App.tsx` mantém o chat montado e coordena a sessão, as rotas e os diálogos. `app/ChatHeader.tsx` reúne os controles do cabeçalho. `app/Workspace.tsx` carrega tarefas, biblioteca, configurações e memória por demanda. O diretório `dist/` é gerado pelo build.
- `app/ScreenFailure.tsx` oferece recuperação quando uma tela falha. Em tarefas, projetos, biblioteca e configurações, o chat permanece montado para preservar o rascunho e a resposta em andamento. Uma recarga completa da página apaga o rascunho. Em verificação de e-mail, reabra o link original.
- `features/auth` mantém prova de e-mail em memória, acompanha sessão entre abas e trata provedores. `features/account` e `features/settings` separam os formulários privados das preferências de apresentação.
- `features/settings` contém navegação, linhas de opção e sincronização do modo do chat. Cada seção carrega os componentes da área selecionada. `features/account` separa perfil, confirmação de endereço, segurança e sessões. `features/library`, `features/memory` e `features/tasks` cuidam dos respectivos dados e controles.
- `features/sidebar` controla os modos da barra e o menu do perfil. `features/projects` pagina projetos e consulta o detalhe por UUID. `features/conversations` compartilha histórico, ações e busca entre as áreas da aplicação.
- `features/chat/composer` concentra ferramentas, preferências de envio, limites de anexos e tratamento da colagem. `ChatPane` fornece os limites e habilitações da instalação. O ditado fica desligado no mock, pois o reconhecimento do navegador pode enviar áudio a terceiros.
- `features/chat/messages` renderiza Markdown GFM e fontes sem HTML bruto nem imagens remotas. Os links de mensagens passam por `shared/security/safeUrl.ts`. O feed assina o texto em andamento por conversa. Cada fragmento atualiza o feed sem renderizar a sidebar e o histórico inteiro.
- `shared/api/contracts` reúne os contratos Zod de identidade, chat e espaço de trabalho. `http.ts` mantém o cliente HTTP, cabeçalhos, tratamento de falhas e upload. `stream.ts` valida eventos SSE com fetch na mesma origem. Use os exports públicos de `@shared/api`. Os testes devem interceptar apenas `**/api/v1/**`, pois o Vite também serve módulos sob `src/shared/api/`.
- `shared/hooks/useResource.ts` controla carregamento, cancelamento e repetição de leituras. `shared/browser/channel.ts` encapsula a abertura de canais entre abas. Se o navegador bloquear essa comunicação, a sessão é consultada novamente ao recuperar o foco.
- `styles.css` é a única entrada do Tailwind. Os temas claro, escuro e do sistema usam os mesmos tokens semânticos. O armazenamento local de aparência é separado por conta. Use classes utilitárias no JSX.

## Histórico e anexos

O React Router usa `/` e `/c/{uuid}` para chats. O backend serve a SPA nas [rotas autorizadas](../docs/IDENTIDADE.md). Configure o proxy da mesma forma, preservando erros HTTP em API e assets. O chat usa páginas de 40 mensagens, IDs locais, cancelamento por AbortController, recibo do request_id e avisos entre abas por BroadcastChannel. Rascunhos de texto vivem apenas na aba e são limpos no logout. Arquivos selecionados permanecem em memória até enviar. `useChatRoute` resolve links, guarda de troca e retorno ao chat. `submitTurn` cuida de uploads, recibos, deduplicação de envio e SSE. `useChat` mantém o histórico, a sincronização e os rascunhos por conversa ou projeto.

O painel direito carrega PDF.js e o worker a partir do próprio build. A prévia OOXML lê XML limitado de DOCX e XLSX. Arquivos binários acima de 16 MiB exigem download. Para textos a prévia lê até 128 KiB. Markdown da prévia ignora HTML e imagens externas. Nenhum resultado do mock confirma execução de uma operação remota.

O teste completo roda com `python -m tests.browser` no backend e usa duas abas do Chromium, PostgreSQL e Redis isolados. Ele interrompe uma resposta, suspende um upload e exclui o chat na outra aba. O Playwright independente cobre desktop e emulação móvel. Em máquinas com pouca RAM, execute `npm.cmd run test:e2e -- --workers=1`.
