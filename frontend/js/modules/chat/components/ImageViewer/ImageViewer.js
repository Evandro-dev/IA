// frontend\js\modules\chat\components\ImageViewer\ImageViewer.js
export function makeImageViewer() {
  // raiz (overlay)
  const root = document.createElement('div');
  root.className = 'imageviewer-root';
  // nasce oculto para nÃ£o cobrir a UI ao montar o host
  root.style.display = 'none';
  root.setAttribute('aria-hidden', 'true');

  const overlay = document.createElement('div');
  overlay.className = 'image-viewer-overlay'; // CSS jÃ¡ faz: position:fixed; inset:0; display:flex; center

  // frame visÃ­vel dentro do overlay
  const frame = document.createElement('figure');
  frame.className = 'image-viewer-frame';
  frame.setAttribute('role', 'dialog');
  frame.setAttribute('aria-modal', 'true');
  frame.setAttribute('aria-label', 'VisualizaÃ§Ã£o de imagem');
  frame.tabIndex = -1; // foco programÃ¡tico quando abrir

  const img = document.createElement('img');
  img.className = 'image-viewer-img';
  img.alt = 'VisualizaÃ§Ã£o ampliada';
  img.decoding = 'async';
  img.loading = 'eager';

  const closeBtn = document.createElement('button');
  closeBtn.className = 'image-viewer-close';
  closeBtn.type = 'button';
  closeBtn.setAttribute('aria-label', 'Fechar visualizaÃ§Ã£o');
  closeBtn.innerHTML = `
    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"
         viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
         stroke-linecap="round" stroke-linejoin="round">
      <line x1="18" y1="6" x2="6" y2="18"/>
      <line x1="6" y1="6" x2="18" y2="18"/>
    </svg>
  `;

  // â¬‡estrutura: ROOT â†’ OVERLAY â†’ FRAME â†’ IMG + CLOSE
  frame.append(img, closeBtn);
  overlay.append(frame);
  root.append(overlay);

  // estado / helpers
  function isOpen() {
    return root.classList.contains('open');
  }

  function open(src) {
    if (src) img.src = src;
    // exibe o root somente ao abrir
    root.style.display = '';
    root.classList.add('open');
    root.removeAttribute('aria-hidden');
    document.documentElement.classList.add('imageviewer-no-scroll');
    // foco no frame para acessibilidade (ESC etc.)
    frame.focus?.();
  }

  function close() {
    root.classList.remove('open');
    // some completamente para nÃ£o interceptar cliques
    root.style.display = 'none';
    root.setAttribute('aria-hidden', 'true');
    document.documentElement.classList.remove('imageviewer-no-scroll');
  }

  // eventos
  overlay.addEventListener('click', close);          // clique fora fecha
  closeBtn.addEventListener('click', close);         // botÃ£o fecha
  frame.addEventListener('click', (e) => e.stopPropagation()); // nÃ£o propaga clique interno

  // ESC fecha
  const onKey = (e) => {
    if (e.key === 'Escape' && isOpen()) {
      e.preventDefault();
      close();
    }
  };
  document.addEventListener('keydown', onKey);

  // API pÃºblica da view
  return { root, open, close, img };
}

