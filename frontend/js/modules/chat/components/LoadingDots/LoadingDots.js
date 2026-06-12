import { createElement } from '../../../../core/dom.js';

// Indicador de Pensamento da IA (Lottie + fallback CSS-only).
export function createLoadingDots(opts = {}) {
  const {
    src = 'https://lottie.host/6ce233a9-faf9-4cc9-a18f-7766d8e11593/37fUnp4wXX.lottie',
    ariaLabel = 'IA está digitando…',
  } = opts;

  const wrapper = createElement('div', { className: 'chat-loader' });
  wrapper.setAttribute('role', 'status');
  wrapper.setAttribute('aria-live', 'polite');

  // Texto acessível (oculto por CSS com .visually-hidden)
  const sr = createElement('span', { className: 'visually-hidden', textContent: ariaLabel });
  wrapper.appendChild(sr);

  const reduceMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches;
  const lottieDefined =
    !!(window.customElements && window.customElements.get && customElements.get('dotlottie-wc'));

  // Sem animação ou sem custom element → fallback CSS-only
  if (reduceMotion || !lottieDefined) {
    wrapper.classList.add('is-fallback');
    return wrapper;
  }

  // Player Lottie
  const player = document.createElement('dotlottie-wc');
  player.className = 'lottie-player';
  player.setAttribute('src', src);
  player.setAttribute('autoplay', '');
  player.setAttribute('loop', '');

  // Falha de rede/CSP → fallback CSS
  player.addEventListener(
    'error',
    () => {
      wrapper.classList.add('is-fallback');
      player.remove();
    },
    { once: true }
  );

  wrapper.appendChild(player);
  return wrapper;
}

// Alias conveniente
export const createLoadingIndicator = createLoadingDots;
