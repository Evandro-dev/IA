import { createElement } from '../../../../core/dom.js';

// Lê variável CSS (px) já resolvida
const readCssPx = (el, varName, fallback = 0) => {
  const v = getComputedStyle(el).getPropertyValue(varName).trim();
  const n = parseFloat(v);
  return Number.isFinite(n) ? n : fallback;
};

const makeToggleButton = () => {
  const btn = createElement('button', {
    type: 'button',
    className: 'collapse-btn',
    'aria-expanded': 'false',
    'aria-label': 'Expandir/contrair'
  });
  btn.innerHTML = `
    <svg class="chevron" viewBox="0 0 16 16" width="12" height="12" aria-hidden="true" focusable="false">
      <path d="M4.47 6.47a.75.75 0 0 1 1.06 0L8 8.94l2.47-2.47a.75.75 0 0 1 1.06 1.06l-3 3a.75.75 0 0 1-1.06 0l-3-3a.75.75 0 0 1 0-1.06z" fill="currentColor"/>
    </svg>
  `;
  return btn;
};

/**
 * Mede a altura real do wrapper; se passar do limite (CSS: --collapse-threshold),
 * devolve um container <div class="collapsible"> com botão (sem mover o wrapper).
 * Se não precisar colapsar, retorna null.
 */
export const upgradeUserContentIfOverflow = (wrapper) => {
  if (!wrapper || !wrapper.isConnected) return null; // precisa estar no DOM

  const naturalHeight = wrapper.scrollHeight;
  const threshold = readCssPx(wrapper, '--collapse-threshold', 0);

  if (!threshold || naturalHeight <= threshold) return null;

  // Cria container colapsável (sem reparent aqui)
  const container = createElement('div', { className: 'collapsible' });
  const btn = makeToggleButton();
  btn.addEventListener('click', () => {
    const open = container.classList.toggle('open');
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  });

  container.append(btn); // wrapper será inserido pelo ChatUI
  return container;
};
