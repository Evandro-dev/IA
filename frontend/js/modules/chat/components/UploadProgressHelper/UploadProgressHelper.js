// frontend/js/modules/chat/components/UploadProgressHelper/UploadProgressHelper.js
// VERSÃO CORRIGIDA - SEM PARÂMETROS DE TAMANHO

import { createProgressRing } from '../ProgressRing/ProgressRing.js';
import { syncSubmitButtonBlockedState } from '../../compose/attachments/ui/submitButtonState.js';

/**
 * Conecta um ProgressRing a um UploadInstance
 * Centraliza toda a lógica de progresso, listeners e cleanup
 * 
 * @param {UploadInstance} uploadInstance - Instância de upload
 * @param {Object} options - Opções
 * @param {string} [options.ariaLabel] - Label acessível
 * @returns {Object} { root, cleanup }
 *   - root: HTMLElement do ProgressRing
 *   - cleanup: Função para desconectar listeners
 */
export function connectUploadProgressRing(uploadInstance, options = {}) {
  if (!uploadInstance) {
    console.warn('⚠️ UploadProgressHelper: uploadInstance não fornecida');
    return { root: null, cleanup: () => {} };
  }

  const { 
    ariaLabel = 'Enviando arquivo'
  } = options;

  // Cria o ProgressRing (sem parâmetros de tamanho)
  const { root, setValue, setStatus } = createProgressRing({
    value: 0,
    showLabel: true,
    ariaLabel,
    status: 'uploading'
  });

  // Adiciona classe para identificação (opcional)
  root.classList.add('upload-progress-ring-instance');

  // Array para rastrear unsubscribers
  const unsubscribers = [];

  const removeAfterDelay = (delayMs, transitionMs = 0) => {
    window.setTimeout(() => {
      if (!root.parentNode) return;

      if (transitionMs > 0) {
        root.style.opacity = '0';
        root.style.transition = `opacity ${transitionMs}ms ease`;
        window.setTimeout(() => {
          if (root.parentNode) root.parentNode.removeChild(root);
        }, transitionMs);
        return;
      }

      root.parentNode.removeChild(root);
    }, delayMs);
  };

  const applySnapshot = (snapshot = {}) => {
    const state = String(snapshot?.state || '').toLowerCase();
    const progress = Number(snapshot?.progress);

    if (state === 'completed') {
      setValue(100);
      setStatus('completed');
      return 'completed';
    }

    if (state === 'error') {
      if (Number.isFinite(progress)) setValue(progress);
      setStatus('error');
      return 'error';
    }

    if (state === 'cancelled') {
      if (Number.isFinite(progress)) setValue(progress);
      setStatus('cancelled');
      return 'cancelled';
    }

    if (Number.isFinite(progress)) {
      setValue(progress);
    }
    setStatus('uploading');
    return 'uploading';
  };

  const initialState = typeof uploadInstance.getState === 'function'
    ? (uploadInstance.getState() || {})
    : {};
  const initialPhase = applySnapshot(initialState);
  syncSubmitButtonBlockedState();

  if (initialPhase === 'completed') {
    removeAfterDelay(1500, 300);
  } else if (initialPhase === 'error') {
    removeAfterDelay(3000, 500);
  } else if (initialPhase === 'cancelled') {
    removeAfterDelay(1000, 0);
  }

  // Registra listeners para eventos de progresso
  const unsubscribeProgress = uploadInstance.onProgress((percentage) => {
    setValue(percentage);
    setStatus('uploading');
  });
  unsubscribers.push(unsubscribeProgress);

  const unsubscribeComplete = uploadInstance.onComplete((fileId) => {
    setValue(100);
    setStatus('completed');
    syncSubmitButtonBlockedState();

    removeAfterDelay(1500, 300);
  });
  unsubscribers.push(unsubscribeComplete);

  const unsubscribeError = uploadInstance.onError((error) => {
    console.error('Upload error:', error);
    setStatus('error');
    syncSubmitButtonBlockedState();

    removeAfterDelay(3000, 500);
  });
  unsubscribers.push(unsubscribeError);

  const unsubscribeCancel = uploadInstance.onCancel(() => {
    setStatus('cancelled');
    syncSubmitButtonBlockedState();

    removeAfterDelay(1000, 0);
  });
  unsubscribers.push(unsubscribeCancel);

  // Função de cleanup
  function cleanup() {
    try {
      // Remove todos os listeners
      for (const unsub of unsubscribers) {
        if (typeof unsub === 'function') {
          unsub();
        }
      }
      unsubscribers.length = 0;
      
      // Remove o elemento do DOM se ainda existir
      if (root && root.parentNode) {
        root.parentNode.removeChild(root);
      }
      syncSubmitButtonBlockedState();
    } catch (e) {
      // Fail silently
      // silencioso
    }
  }

  return { root, cleanup };
}
