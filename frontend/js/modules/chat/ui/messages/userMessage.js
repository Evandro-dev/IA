import { createElement, appendPlainWithInlineCode } from '../utils/domUtils.js';
import {
  copyTextToClipboard,
  createCopyActionButton,
  createUserBubble,
  flashCopiedState,
} from './base/MessageBubble.js';
import { renderImage, renderImageGroup, renderAttachmentGroup } from '../renderers/AttachmentRenderer.js';
import { renderCodePreviews } from '../renderers/CodeRenderer.js';
import { upgradeUserContentIfOverflow } from '../../components/Collapsible/Collapsible.js';

function createTurnActions({ side = 'end', onCopy, onEdit } = {}) {
  const actions = createElement('div', {
    className: `turn-actions turn-actions--${side}`,
    'aria-hidden': 'false',
  });

  const btnCopy = createCopyActionButton({
    className: 'turn-action',
    ariaLabel: 'Copiar',
    title: 'Copiar',
  });

  const btnEdit = createElement('button', {
    className: 'turn-action',
    type: 'button',
    'aria-label': 'Editar mensagem',
  });
  btnEdit.innerHTML = '✎';

  btnCopy.addEventListener('click', (e) => {
    e.preventDefault();
    e.stopPropagation();
    onCopy?.();
  });

  btnEdit.addEventListener('click', (e) => {
    e.preventDefault();
    e.stopPropagation();
    onEdit?.();
  });

  actions.append(btnCopy, btnEdit);
  return actions;
}

function isAttachmentType(type) {
  return type === 'attachment-group' || type === 'image-group' || type === 'image';
}

export function createUserMessage(chatFeed, content, type = 'text') {
  const row = createElement('div', {
    className: 'chat-message user-row',
    'data-message-author-role': 'user',
    dir: 'auto',
  });

  const outer = createElement('div', { className: 'turn-outer' });
  const inner = createElement('div', { className: 'turn-inner', tabIndex: '-1' });
  const grow = createElement('div', { className: 'turn-grow' });

  const message = createElement('div', {
    className: 'text-message',
    'data-message-author-role': 'user',
    dir: 'auto',
  });

  const align = createElement('div', { className: 'turn-align turn-align--end' });

  const hasCombinedPayload =
    content &&
    typeof content === 'object' &&
    !(content instanceof HTMLElement) &&
    ('text' in content || 'attachments' in content);

  const textValue = hasCombinedPayload ? (content.text ?? '') : (type === 'text' ? content : '');
  const attachmentsValue = hasCombinedPayload
    ? (content.attachments ?? null)
    : (isAttachmentType(type) ? content : null);

  const hasAttachments = Array.isArray(attachmentsValue)
    ? attachmentsValue.length > 0
    : !!attachmentsValue;

  const hasText =
    typeof textValue === 'string'
      ? textValue.trim().length > 0
      : (textValue instanceof HTMLElement);

  if (hasAttachments) {
    const attachmentsContainer = createElement('div', { className: 'message-attachments' });
    const resolvedType = hasCombinedPayload ? 'attachment-group' : type;

    let mediaNode;
    if (resolvedType === 'attachment-group') {
      mediaNode = renderAttachmentGroup(attachmentsValue);
    } else if (resolvedType === 'image-group') {
      mediaNode = renderImageGroup(attachmentsValue);
    } else {
      mediaNode = renderImage(attachmentsValue, 'Imagem enviada pelo usuario');
    }

    attachmentsContainer.appendChild(mediaNode);
    align.appendChild(attachmentsContainer);
  }

  let bubble = null;
  let bubbleContent = null;

  if (hasText) {
    const isMultiline = typeof textValue === 'string' && textValue.includes('\n');
    const textDiv = createElement('div', { className: 'message-content' });

    if (textValue instanceof HTMLElement) {
      textDiv.appendChild(textValue);
    } else {
      const raw = String(textValue ?? '');
      const usedPreview = renderCodePreviews(textDiv, raw, 'user');
      if (!usedPreview) appendPlainWithInlineCode(textDiv, raw);
    }

    bubbleContent = textDiv;
    bubble = createUserBubble(bubbleContent, { multiline: isMultiline });
    align.appendChild(bubble);

    requestAnimationFrame(() => {
      const wrapper = bubbleContent;
      const container = upgradeUserContentIfOverflow(wrapper);
      if (!container) return;

      bubble.replaceChild(container, wrapper);
      container.appendChild(wrapper);
      bubble.setAttribute('data-multiline', '');
    });
  }

  message.appendChild(align);

  if (bubble) {
    const actions = createTurnActions({
      side: 'end',
      onCopy: async () => {
        const rawText = typeof textValue === 'string' ? textValue : (bubble.textContent || '');
        const ok = await copyTextToClipboard(rawText);
        if (ok) flashCopiedState(row);
      },
      onEdit: () => {
        row.dispatchEvent(new CustomEvent('turn:edit', { bubbles: true }));
      },
    });

    const actionsRow = createElement('div', { className: 'turn-actions-row turn-actions-row--end' });
    actionsRow.appendChild(actions);
    message.appendChild(actionsRow);
  }

  grow.appendChild(message);
  inner.appendChild(grow);
  outer.appendChild(inner);

  row.appendChild(outer);
  chatFeed.appendChild(row);

  return row;
}
