/**
 * @file frontend\js\modules\chat\compose\attachments\preview\previewScheduler.js
 *
 * Scheduler do preview do composer.
 * - Evita renders repetidos, consolidando mÃºltiplos pedidos em uma microtask.
 * - MantÃ©m o Ãºltimo elemento de host (container do preview) e chama a funÃ§Ã£o de render registrada.
 *
 * Fluxo:
 * - previewRenderer registra setRenderFn(renderFn) uma vez.
 * - demais mÃ³dulos chamam requestPreviewUpdate(host?) para disparar render agendado.
 */
let __renderScheduled = false;
let __lastPreviewEl = null;
let __renderFn = null;

function resolvePreviewHost(targetEl = null) {
  if (targetEl) return targetEl;
  if (__lastPreviewEl) return __lastPreviewEl;
  return window.__chatDomRefs?.filePreview || null;
}

export const setRenderFn = (fn) => {
  __renderFn = (typeof fn === 'function') ? fn : null;
};

export const requestPreviewUpdate = (targetEl = null) => {
  const previewHost = resolvePreviewHost(targetEl);
  if (previewHost) __lastPreviewEl = previewHost;
  if (!__lastPreviewEl) return;
  if (!__renderFn) return;
  if (__renderScheduled) return;

  __renderScheduled = true;
  queueMicrotask(() => {
    __renderScheduled = false;
    __renderFn(__lastPreviewEl);
  });
};

