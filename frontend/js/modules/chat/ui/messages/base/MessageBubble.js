// frontend/js/ui/messages/base/MessageBubble.js
import { createElement } from '../../utils/domUtils.js';

export const COPY_ICON_SVG = `
<svg width="20" height="20" viewBox="0 0 24 24" fill="none"
  xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">
  <path d="M16 12.9V17.1C16 20.6 14.6 22 11.1 22H6.9C3.4 22 2 20.6 2 17.1V12.9C2 9.4 3.4 8 6.9 8H11.1C14.6 8 16 9.4 16 12.9Z"
    stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path>
  <path d="M22 6.9V11.1C22 14.6 20.6 16 17.1 16H16V12.9C16 9.4 14.6 8 11.1 8H8V6.9C8 3.4 9.4 2 12.9 2H17.1C20.6 2 22 3.4 22 6.9Z"
    stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path>
</svg>
`;

function markMultilineIfWrapped(bubble) {
  // roda após entrar no DOM pra ter medidas reais
  requestAnimationFrame(() => {
    const cs = window.getComputedStyle(bubble);
    const lineHeight = parseFloat(cs.lineHeight);

    // fallback se line-height vier "normal"
    const lh = Number.isFinite(lineHeight) ? lineHeight : (parseFloat(cs.fontSize) * 1.35);

    // Altura interna do conteúdo
    const contentEl = bubble.querySelector('.message-content') || bubble;
    const h = contentEl.getBoundingClientRect().height;

    // Se passou de ~1 linha, marca como multiline
    if (h > lh * 1.6) {
      bubble.setAttribute('data-multiline', '');
    } else {
      bubble.removeAttribute('data-multiline');
    }
  });
}

export async function copyTextToClipboard(text) {
  const value = String(text ?? '');
  if (!value) return false;
  if (!navigator?.clipboard?.writeText) return false;

  try {
    await navigator.clipboard.writeText(value);
    return true;
  } catch {
    return false;
  }
}

export function flashCopiedState(target, duration = 700, className = 'turn-copied') {
  if (!(target instanceof HTMLElement)) return;
  target.classList.add(className);
  window.setTimeout(() => target.classList.remove(className), duration);
}

export function setCopyButtonFeedback(
  button,
  ok,
  {
    defaultTitle = 'Copiar',
    successTitle = 'Copiado!',
    errorTitle = 'Nao foi possivel copiar',
    resetDelay = 1200,
  } = {},
) {
  if (!(button instanceof HTMLElement)) return;

  button.title = ok ? successTitle : errorTitle;
  if (ok) {
    button.dataset.copied = 'true';
  } else {
    delete button.dataset.copied;
  }

  window.setTimeout(() => {
    button.title = defaultTitle;
    delete button.dataset.copied;
  }, resetDelay);
}

export function createCopyActionButton({
  className = 'turn-action',
  title = 'Copiar',
  ariaLabel = 'Copiar',
} = {}) {
  const button = createElement('button', {
    className,
    type: 'button',
    'aria-label': ariaLabel,
    title,
  });

  button.innerHTML = COPY_ICON_SVG.trim();
  return button;
}

export function createUserBubble(content, options = {}) {
  const bubble = createElement('div', {
    className: 'message-bubble message-bubble--user'
  });

  if (content instanceof HTMLElement) {
    bubble.appendChild(content);
  } else {
    bubble.textContent = String(content ?? '');
  }

  // mantém o comportamento atual (por \n), mas também corrige wrap
  if (options.multiline) bubble.setAttribute('data-multiline', '');
  markMultilineIfWrapped(bubble);

  return bubble;
}
