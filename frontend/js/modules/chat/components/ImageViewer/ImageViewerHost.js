// frontend\js\modules\chat\components\ImageViewer\ImageViewerHost.js
import { makeImageViewer } from './ImageViewer.js';

let __host;

// Guarda teardown por container (idempotÃªncia real)
const __delegationByContainer = new WeakMap();

export function getImageViewerHost() {
  if (__host) return __host;

  // 1) Cria o shell â€” nasce oculto (ver ImageViewer.js)
  const viewer = makeImageViewer();
  document.body.appendChild(viewer.root);

  // 2) API do host
  function open(src) {
    viewer.open(src);
  }
  function close() {
    viewer.close();
  }

  /**
   * DelegaÃ§Ã£o global: qualquer elemento com [data-open-image-viewer]
   * abre o viewer. Retorna uma funÃ§Ã£o de teardown.
   *
   * Idempotente por container: chamar repetidas vezes no mesmo container
   * nÃ£o adiciona listeners duplicados.
   */
  function enableDelegation(container = document) {
    // idempotÃªncia: se jÃ¡ tiver ligado nesse container, retorna o teardown existente
    const existing = __delegationByContainer.get(container);
    if (existing) return existing;

    const OPEN_ATTR = 'data-open-image-viewer';

    const resolveSrc = (el) => {
      let src = el.getAttribute(OPEN_ATTR);
      if (!src || src === 'self') {
        if (el.tagName === 'IMG' && el.src) return el.src;
        const inner = el.querySelector('img');
        if (inner?.src) return inner.src;
        return null;
      }
      return src;
    };

    const tryOpenFrom = (start) => {
      // NÃ£o abre se o clique veio de um botÃ£o de remover/fechar
      if (start?.closest?.('.remove-btn,[data-ignore-image-viewer="true"]')) return false;

      const el = start?.closest?.(`[${OPEN_ATTR}]`);
      if (!el) return false;

      const src = resolveSrc(el);
      if (!src) return false;

      open(src);
      return true;
    };

    const onClick = (e) => {
      if (tryOpenFrom(e.target)) e.preventDefault();
    };

    const onKeyDown = (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        if (tryOpenFrom(e.target)) e.preventDefault();
      }
    };

    // capture-phase: roda mesmo se alguÃ©m der stopPropagation no bubble
    container.addEventListener('click', onClick, { capture: true });
    container.addEventListener('keydown', onKeyDown, { capture: true });

    const teardown = () => {
      container.removeEventListener('click', onClick, { capture: true });
      container.removeEventListener('keydown', onKeyDown, { capture: true });
      __delegationByContainer.delete(container);
    };

    __delegationByContainer.set(container, teardown);
    return teardown;
  }

  // garante delegaÃ§Ã£o global no document uma Ãºnica vez
  enableDelegation(document);

  __host = { open, close, enableDelegation, root: viewer.root };
  return __host;
}

// Exports de conveniÃªncia
export const openImageViewer = (src) => getImageViewerHost().open(src);
export const closeImageViewer = () => getImageViewerHost().close();

/**
 * ConveniÃªncia: idempotente por container, por causa do WeakMap no host.
 */
export function enableImageViewerDelegation(container = document) {
  return getImageViewerHost().enableDelegation(container);
}

