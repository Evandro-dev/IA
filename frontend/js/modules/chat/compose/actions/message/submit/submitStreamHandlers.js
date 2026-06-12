import { appendMessage } from '../../../../ui/ChatUI.js';
import { showToast } from '/js/utils/feedback/toast.js';

export function createSubmitStreamHandlers({
  dom,
  loadingRow,
  renderer,
  liveSources,
  ciAnalysis,
  finalizeOnce,
  persistOpenAIResponseState,
  applyContinuationRecovery,
}) {
  let alreadyErrored = false;

  return {
    handlers: {
      onCreated: (payload) => {
        persistOpenAIResponseState(payload);
        liveSources?.mergeMetadata(payload);
      },
      onTextDelta: (payload) => {
        liveSources?.markTextActivity();
        renderer?.onTextDelta(payload);
      },
      onTextDone: () => {
        renderer?.onTextDone?.();
      },
      onBlockOpen: (payload) => {
        liveSources?.markTextActivity();
        renderer?.onBlockOpen(payload);
      },
      onBlockDelta: (payload) => {
        liveSources?.markTextActivity();
        renderer?.onBlockDelta(payload);
      },
      onBlockClose: (payload) => {
        liveSources?.markTextActivity();
        renderer?.onBlockClose(payload);
      },
      onMetadataUpdate: (payload) => {
        liveSources?.mergeMetadata(payload);
        ciAnalysis?.mergeMetadata(payload);
        liveSources?.applyNow({ decorateInline: false });
        liveSources?.refreshInlineNow?.();
        liveSources?.scheduleInlineSourcesAfterIdle(700);
      },
      onAutoContinueReset: () => {
        renderer?.reset?.();
        liveSources?.reset?.();
      },
      onContinuationRecovered: (payload) => {
        applyContinuationRecovery?.(payload);
        console.warn('[submitMessage] continuation context recovered:', payload);
        showToast({
          message: 'Contexto anterior expirou; continuei este turno como uma nova resposta.',
          type: 'warning',
          duration: 3200,
        });
      },
      onCIInProgress: (payload) => {
        ciAnalysis?.onCIInProgress(payload);
      },
      onCIInterpreting: (payload) => {
        ciAnalysis?.onCIInterpreting(payload);
      },
      onCICodeDelta: (payload) => {
        ciAnalysis?.onCICodeDelta(payload);
      },
      onCICodeDone: (payload) => {
        ciAnalysis?.onCICodeDone(payload);
      },
      onCICompleted: (payload) => {
        ciAnalysis?.onCICompleted(payload);
      },
      onCompleted: (payload) => {
        persistOpenAIResponseState(payload);

        liveSources?.mergeMetadata(payload);
        ciAnalysis?.finalize(payload);
        renderer?.finalize?.();
        liveSources?.applyNow({ decorateInline: true });

        if (loadingRow) loadingRow.classList.remove('loading');
        showToast({ message: 'Resposta completa!', type: 'success', duration: 2000 });
        void finalizeOnce();
      },
      onError: (payload) => {
        alreadyErrored = true;

        if (loadingRow?.parentNode) {
          loadingRow.remove();
        }

        const title = String(payload?.title || '').trim();
        const message = String(payload?.message || payload?.detail || '').trim();
        const errorMsg = message
          ? (title && title !== message ? `${title}: ${message}` : message)
          : (title || 'Erro ao conectar com a IA');
        ciAnalysis?.markError(errorMsg);
        showToast({ message: errorMsg, type: 'error', duration: 4000 });
        appendMessage(dom.chatFeed, 'assistant', `Erro: ${errorMsg}`);
        void finalizeOnce();
      },
      onClosed: () => {
        if (!alreadyErrored && loadingRow) {
          loadingRow.classList.remove('loading');
        }
        void finalizeOnce();
      },
    },
    hasErrored() {
      return alreadyErrored;
    },
  };
}
