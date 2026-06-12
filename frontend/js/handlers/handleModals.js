let globalModalEventsBound = false;

export function handleGlobalModalEvents() {
  if (globalModalEventsBound) return;
  globalModalEventsBound = true;

  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      fecharModaisAbertos();
    }
  });

  document.addEventListener('click', (e) => {
    const activeModal = document.querySelector('.modal:not(.hidden)');
    const modalContent = activeModal?.querySelector('.modal-content');

    if (activeModal && modalContent && !modalContent.contains(e.target)) {
      window.fecharModal?.();
    }
  });
}

function fecharModaisAbertos() {
  // Fecha qualquer modal com classe `.modal` visível
  const modaisVisiveis = document.querySelectorAll('.modal:not(.hidden)');
  modaisVisiveis.forEach(modal => {
    if (typeof window.fecharModal === 'function') {
      window.fecharModal(modal);
    } else {
      modal.classList.add('hidden');
    }
  });

  // Fecha visualizador de imagem, se estiver aberto
  const viewer = document.querySelector('.image-viewer-overlay');
  if (viewer) {
    viewer.remove();
    document.body.style.overflow = 'auto';
  }
}
