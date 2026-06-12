import { releaseSubmittedAttachments } from '../../../attachments/state/FilesState.js';
import { resetRenderer } from '../../../../../../utils/markdownRenderer.js';
import { clearComposerText, updateUIState } from './submitUiHelpers.js';

export function createSubmitFinalizer({ dom, getLiveSources }) {
  let finalized = false;
  let finalizingPromise = null;

  return async function finalizeOnce() {
    if (finalized) return finalizingPromise;
    finalized = true;

    finalizingPromise = (async () => {
      clearComposerText(dom.textarea);

      try {
        await releaseSubmittedAttachments();
      } catch {}

      updateUIState(false, dom.submitButton);
      document.body.classList.remove('chat-active');

      if (dom.fileInput) dom.fileInput.value = '';
      if (dom.filePreview) dom.filePreview.classList.remove('active');

      getLiveSources?.()?.dispose?.();
      resetRenderer();
      window.__chatIsProcessing = false;
    })();

    return finalizingPromise;
  };
}
