/**
 * Cria um botão de remover (X) reutilizável
 * Usado em PreviewItem (imagens) e ArchivePastePreview (arquivos/código)
 *
 * Agora retorna um "slot" (div) do tamanho do botão, para unificar posicionamento
 * nos dois previews (perto do raio superior direito).
 *
 * @param {Object} config
 * @param {() => void} config.onRemove - Callback ao clicar no botão X
 * @param {string} [config.variant='image'] - 'image' (preto) ou 'archive' (branco)
 * @param {string} [config.ariaLabel='Remover'] - Label acessível
 * @returns {HTMLDivElement} Slot (div) com o botão dentro
 */
export function createRemoveButton({
  onRemove,
  variant = 'image',
  ariaLabel = 'Remover'
} = {}) {
  const slot = document.createElement('div');
  slot.className = `remove-slot remove-slot--${variant}`;

  const btn = document.createElement('button');
  btn.className = `remove-btn remove-btn--${variant}`;
  btn.type = 'button';
  btn.setAttribute('aria-label', ariaLabel);
  btn.title = 'Remover';

  btn.innerHTML = `
    <svg xmlns="http://www.w3.org/2000/svg" width="17" height="17" viewBox="0 0 24 24"
         fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <line x1="18" y1="6" x2="6" y2="18" />
      <line x1="6" y1="6" x2="18" y2="18" />
    </svg>
  `;

  btn.addEventListener('click', (e) => {
    e.preventDefault();
    e.stopPropagation();
    onRemove?.();
  });

  slot.appendChild(btn);
  return slot;
}