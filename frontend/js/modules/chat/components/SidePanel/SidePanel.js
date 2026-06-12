// frontend/js/modules/chat/components/SidePanel/SidePanel.js
// Painel lateral minimalista (sem título simples). Mantém API compatível.

export function makeSidePanel() {
  // raiz (overlay + painel)
  const root = document.createElement('div');
  root.className = 'sidepanel-root';

  const overlay = document.createElement('div');
  overlay.className = 'sidepanel-overlay';

  const panel = document.createElement('aside');
  panel.className = 'sidepanel';
  panel.setAttribute('role', 'dialog');
  panel.setAttribute('aria-modal', 'true');
  panel.setAttribute('aria-label', 'Painel lateral');

  // header (sem <h3.sidepanel-title>)
  const header = document.createElement('header');
  header.className = 'sidepanel-header';

  const closeBtn = document.createElement('button');
  closeBtn.className = 'sidepanel-close';
  closeBtn.type = 'button';
  closeBtn.setAttribute('aria-label', 'Fechar');
  closeBtn.innerHTML = `
    <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18"
         viewBox="0 0 24 24" fill="none" stroke="currentColor"
         stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <line x1="18" y1="6" x2="6" y2="18"/>
      <line x1="6" y1="6" x2="18" y2="18"/>
    </svg>
  `;

  header.appendChild(closeBtn);

  const content = document.createElement('div');
  content.className = 'sidepanel-content';

  panel.append(header, content);
  root.append(overlay, panel);

  // helpers
  function open({ title = '', content: node } = {}) {
    // mantemos compatibilidade, mas ignoramos "title" visualmente (não existe mais <h3>)
    if (title) {
      // usa como aria-label para acessibilidade
      panel.setAttribute('aria-label', String(title));
    }
    setContent(node);
    document.documentElement.classList.add('sidepanel-no-scroll');
    root.classList.add('open');
  }

  function close() {
    root.classList.remove('open');
    document.documentElement.classList.remove('sidepanel-no-scroll');
  }

  function setContent(node) {
    content.innerHTML = '';
    if (node instanceof Node) content.appendChild(node);
  }

  function setTitle(_text = '') {
    // API mantida para evitar quebrar chamadas antigas; no-op visual
    if (_text) panel.setAttribute('aria-label', String(_text));
  }

  // eventos
  overlay.addEventListener('click', close);
  closeBtn.addEventListener('click', close);

  // ESC fecha
  const onKey = (e) => {
    if (e.key === 'Escape' && root.classList.contains('open')) {
      e.preventDefault();
      close();
    }
  };
  document.addEventListener('keydown', onKey);

  // anexar/desmontar
  const api = { root, open, close, setContent, setTitle };
  // quem cria (SidePanelHost) é responsável por inserir em document.body
  return api;
}
