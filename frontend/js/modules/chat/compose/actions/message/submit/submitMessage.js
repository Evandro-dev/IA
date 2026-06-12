import {
  appendMessage,
  showLoadingMessage,
} from '../../../../ui/ChatUI.js';

import { showToast } from '/js/utils/feedback/toast.js';
import { getErrorInfo } from '../../../../../../utils/feedback/errorMapper.js';

import { setAbortController } from '../cancel/cancelProcessing.js';
import { stream } from '../../../../../../services/api/openAI/responseAPI/stream_chat/index.js';
import { isAIEnabled } from '../../../../../../tests/aiToggle.js';
import {
  applyContinuationRecovery,
  bootOpenAIStateGlobals,
  ensureConversationId,
  getContinuationState,
  getOpenAIStateMode,
  persistOpenAIResponseState,
  writeOpenAIState,
} from './openAIState.js';
import {
  extractErrorCode,
} from './submitHelpers.js';
import { updateUIState } from './submitUiHelpers.js';
import { createLiveSourcesController } from './liveSourcesController.js';
import {
  ensureOpenAIUploads,
  validateComposerInput,
} from './submitValidation.js';
import {
  appendUserTurn,
  createLoadingRenderer,
  renderDisabledAIResponse,
} from './submitView.js';
import { getComposerInput } from './submitComposerInput.js';
import { createSubmitFinalizer } from './submitFinalizer.js';
import { buildSearchPolicyContext } from './searchPolicyContext.js';
import { createSubmitStreamHandlers } from './submitStreamHandlers.js';

bootOpenAIStateGlobals();

export async function submitMessage() {
  if (window.__chatIsProcessing) {
    const { message, type, debug } = getErrorInfo('answer_in_progress', 400);
    showToast({ message: `${debug} - ${message}`, type, duration: 3000 });
    return;
  }

  window.__chatIsProcessing = true;

  const dom = window.__chatDomRefs;
  const composer = getComposerInput(dom);

  if (!validateComposerInput({ ...composer, fileInput: dom.fileInput })) {
    window.__chatIsProcessing = false;
    return;
  }

  const aiEnabledNow = isAIEnabled();

  let openAIFileIds = [];
  try {
    openAIFileIds = ensureOpenAIUploads({
      enabled: aiEnabledNow,
      hasFiles: composer.hasFiles,
      hasCode: composer.hasCode,
      files: composer.files,
      codeClips: composer.codeClips,
    });
  } catch (error) {
    showToast({
      message: String(error?.message || 'Uploads ainda nao concluidos.'),
      type: 'error',
      duration: 4500,
    });
    window.__chatIsProcessing = false;
    return;
  }

  let loadingRow = null;
  let closeSSE = null;
  let renderer = null;
  let liveSources = null;
  let ciAnalysis = null;

  const finalizeOnce = createSubmitFinalizer({
    dom,
    getLiveSources: () => liveSources,
  });

  try {
    updateUIState(true, dom.submitButton);
    document.body.classList.add('chat-active');

    appendUserTurn({
      dom,
      text: composer.text,
      files: composer.files,
      codeClips: composer.codeClips,
    });

    if (!aiEnabledNow) {
      await renderDisabledAIResponse({
        dom,
        text: composer.text,
        files: composer.files,
      });

      await finalizeOnce();
      return;
    }

    const stateMode = getOpenAIStateMode();
    writeOpenAIState({ state_mode: stateMode });

    if (stateMode === 'conversation') {
      await ensureConversationId();
    }

    const continuationState = getContinuationState();
    const policyContext = buildSearchPolicyContext(dom.chatFeed);
    loadingRow = showLoadingMessage(dom.chatFeed);
    liveSources = createLiveSourcesController({ loadingRow });
    const loadingView = createLoadingRenderer(loadingRow, liveSources);
    renderer = loadingView.renderer;
    ciAnalysis = loadingView.ciAnalysis;
    if (openAIFileIds.length || continuationState.ci_container_id) {
      ciAnalysis?.primePending?.();
    }
    const { handlers } = createSubmitStreamHandlers({
      dom,
      loadingRow,
      renderer,
      liveSources,
      ciAnalysis,
      finalizeOnce,
      persistOpenAIResponseState,
      applyContinuationRecovery,
    });

    closeSSE = stream(
      {
        input: composer.text || undefined,
        file_ids: openAIFileIds,
        extras: {
          ci: true,
          ci_container_id: continuationState.ci_container_id || undefined,
          ci_policy_context: policyContext || undefined,
          search_policy_context: policyContext || undefined,
        },
        previous_response_id: continuationState.previous_response_id || undefined,
        conversation_id: continuationState.conversation_id || undefined,
      },
      handlers,
    );

    setAbortController({
      abort: () => {
        try {
          closeSSE?.();
        } catch {}
      },
    });
  } catch (error) {
    if (loadingRow?.parentNode) {
      loadingRow.remove();
    }

    console.error('[submitMessage] failed:', error);

    const message = String(error?.message || '');
    if (message.includes('attachmentId e obrigatorio') || message.includes('clipId e obrigatorio')) {
      showToast({ message, type: 'error', duration: 4500 });
      appendMessage(dom.chatFeed, 'assistant', `Erro: ${message}`);
    } else {
      const code = extractErrorCode(error?.message);
      const { message: mappedMessage, type, debug } = getErrorInfo(code, 500);
      showToast({ message: `${debug} - ${mappedMessage}`, type, duration: 4000 });
      appendMessage(dom.chatFeed, 'assistant', `Erro: ${message || 'Falha ao processar sua mensagem.'}`);
    }

    await finalizeOnce();
  }
}
