import { createElement } from '../utils/domUtils.js';
import {
  copyTextToClipboard,
  createCopyActionButton,
  flashCopiedState,
} from './base/MessageBubble.js';
import { createAssistantAvatar } from '../../components/Avatar/AssistantAvatar.js';
import { renderImage, renderImageGroup, renderAttachmentGroup } from '../renderers/AttachmentRenderer.js';
import { renderCodePreviews } from '../renderers/CodeRenderer.js';
import { renderMarkdown } from '../../../../utils/markdownRenderer.js';

function createTurnActions({ side = 'start', onCopy } = {}) {
  const actions = createElement('div', {
    className: `turn-actions turn-actions--${side}`,
    'aria-hidden': 'false',
  });

  const btnCopy = createCopyActionButton({
    className: 'turn-action',
    ariaLabel: 'Copiar',
    title: 'Copiar',
  });

  btnCopy.addEventListener('click', (e) => {
    e.preventDefault();
    e.stopPropagation();
    onCopy?.();
  });

  actions.append(btnCopy);
  return actions;
}

export function createAssistantMessage(chatFeed, content, type = 'text') {
  const row = createElement('div', {
    className: 'chat-message assistant-row',
    'data-sender': 'assistant',
    role: 'listitem',
    'aria-live': 'polite',
  });

  const outer = createElement('div', { className: 'turn-outer' });
  const inner = createElement('div', { className: 'turn-inner', tabIndex: '-1' });
  const grow = createElement('div', { className: 'turn-grow' });

  const head = createElement('div', { className: 'assistant-head' });
  head.appendChild(createAssistantAvatar());

  const message = createElement('div', {
    className: 'text-message',
    'data-message-author-role': 'assistant',
    dir: 'auto',
  });

  const align = createElement('div', { className: 'turn-align turn-align--start' });
  const wrapper = createElement('div', { className: 'message-content' });
  const meta = createElement('div', {
    className: 'assistant-meta',
    hidden: true,
  });

  if (type === 'attachment-group' || type === 'image-group' || type === 'image') {
    if (type === 'attachment-group') {
      wrapper.appendChild(renderAttachmentGroup(content, row));
    } else if (type === 'image-group') {
      wrapper.appendChild(renderImageGroup(content, row));
    } else {
      wrapper.appendChild(renderImage(content, 'Imagem do assistente', row));
    }
  } else if (content instanceof HTMLElement) {
    wrapper.appendChild(content);
  } else {
    const raw = String(content ?? '');
    const usedPreview = renderCodePreviews(wrapper, raw, 'assistant');

    if (!usedPreview) {
      const markdownContainer = document.createElement('div');
      markdownContainer.className = 'markdown-body';
      renderMarkdown(raw, markdownContainer);
      wrapper.appendChild(markdownContainer);
    }
  }

  const actions = createTurnActions({
    side: 'start',
    onCopy: async () => {
      const textToCopy = typeof content === 'string' ? content : (wrapper.textContent || '');
      const ok = await copyTextToClipboard(textToCopy);
      if (ok) flashCopiedState(row);
    },
  });

  const actionsRow = createElement('div', { className: 'turn-actions-row turn-actions-row--start' });
  actionsRow.appendChild(actions);

  align.appendChild(wrapper);
  message.appendChild(align);
  message.appendChild(meta);
  message.appendChild(actionsRow);

  head.appendChild(message);

  grow.appendChild(head);
  inner.appendChild(grow);
  outer.appendChild(inner);

  row.appendChild(outer);
  chatFeed.appendChild(row);

  row.__assistantMeta = meta;
  row.__assistantActions = actions;
  row.__assistantActionsRow = actionsRow;
  row.__assistantContent = wrapper;

  return row;
}
