import { appendMessage } from '../../../../ui/ChatUI.js';
import { MessageRenderer } from '../render/messageRenderer.js';
import { runIfDisabledAI } from '../../../../../../tests/aiToggle.js';
import { createCodeInterpreterAnalysisCard } from '../../../../components/CodeInterpreterAnalysis/CodeInterpreterAnalysisCard.js';
import {
  buildDisabledAIAssets,
  buildUserMessageItems,
  clearComposerText,
} from './submitHelpers.js';

function resetComposerPreviewShell(filePreviewEl) {
  if (!filePreviewEl) return;
  filePreviewEl.innerHTML = '';
  filePreviewEl.classList.remove('active');
}

export function appendUserTurn({ dom, text, files, codeClips }) {
  const items = buildUserMessageItems(files, codeClips);

  if (text || items.length) {
    appendMessage(dom.chatFeed, 'user', {
      text,
      attachments: items.length ? items : null,
    }, 'text');

    clearComposerText(dom.textarea);
  }

  if (dom.filePreview) {
    resetComposerPreviewShell(dom.filePreview);
  }

  if (dom.fileInput) {
    dom.fileInput.value = '';
  }
}

export async function renderDisabledAIResponse({ dom, text, files }) {
  const assistantRow = appendMessage(dom.chatFeed, 'assistant', '');
  const contentElement = assistantRow.querySelector('.message-content') || assistantRow;
  contentElement.innerHTML = '';

  const markdownContainer = document.createElement('div');
  contentElement.appendChild(markdownContainer);

  const { base64Images, base64Files } = await buildDisabledAIAssets(files);

  await runIfDisabledAI({
    message: text,
    base64Images,
    base64Files,
    contentElement: markdownContainer,
    fakeLatencyMs: 2000,
    useTyping: false,
  });
}

export function createLoadingRenderer(loadingRow, liveSources) {
  const contentElement = loadingRow.querySelector('.message-content') || loadingRow;
  contentElement.innerHTML = '';

  const ciAnalysis = createCodeInterpreterAnalysisCard();
  contentElement.appendChild(ciAnalysis.element);

  const markdownContainer = document.createElement('div');
  markdownContainer.className = 'markdown-body';
  contentElement.appendChild(markdownContainer);

  const renderer = new MessageRenderer(markdownContainer, {
    afterTextRender: (container) => liveSources.handleAfterTextRender(container),
    beforeTextCommit: (nextContainer, currentContainer) => liveSources.handleBeforeTextCommit(nextContainer, currentContainer),
  });

  return {
    renderer,
    ciAnalysis,
  };
}
