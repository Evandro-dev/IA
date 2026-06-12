import { createElement } from '../../../../core/dom.js';
import { connectUploadProgressRing } from '../UploadProgressHelper/UploadProgressHelper.js';

const VIEW_ICON_SVG = `
<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" aria-hidden="true" viewBox="0 0 24 24" fill="none">
  <path d="M2.062 12.348a1 1 0 0 1 0-.696C3.538 7.57 7.366 5 12 5c4.634 0 8.462 2.57 9.938 6.652a1 1 0 0 1 0 .696C20.462 16.43 16.634 19 12 19c-4.634 0-8.462-2.57-9.938-6.652Z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="12" cy="12" r="3" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
`;

const REMOVE_ICON_SVG = `
<svg xmlns="http://www.w3.org/2000/svg" width="77" height="87" aria-hidden="true" viewBox="0 0 77 87">
  <path d="M45.5 85.25h-14c-11.94 0-20.05-7.25-21.19-18.91l-3.8-42.83c0-.09-.01-.18-.01-.27h-2c-1.66 0-3-1.34-3-3s1.34-3 3-3h15.2C21.13 7.9 28.48 1.75 38.5 1.75s17.37 6.15 18.79 15.5H72.5c1.66 0 3 1.34 3 3s-1.34 3-3 3h-2c0 .09 0 .18-.01.27l-3.8 42.8c-1.13 11.69-9.25 18.93-21.19 18.93m-32.99-62 3.78 42.53c.83 8.55 6.38 13.47 15.21 13.47h14c8.84 0 14.38-4.92 15.21-13.49l3.77-42.51zm13.29-6h25.4c-1.28-5.92-5.97-9.5-12.7-9.5s-11.42 3.58-12.7 9.5m21.2 46c-1.66 0-3-1.34-3-3v-21c0-1.66 1.34-3 3-3s3 1.34 3 3v21c0 1.66-1.34 3-3 3m-16 0c-1.66 0-3-1.34-3-3v-21c0-1.66 1.34-3 3-3s3 1.34 3 3v21c0 1.66-1.34 3-3 3" style="fill:#ff6764"/>
</svg>
`;

function isHTMLElement(value) {
  return value instanceof HTMLElement || value instanceof SVGElement;
}

function normalizeKind(kind) {
  const value = String(kind || '').trim().toLowerCase();
  if (value === 'image') return 'image';
  if (value === 'code') return 'code';
  if (value === 'doc') return 'doc';
  if (value === 'file') return 'file';
  return 'file';
}

function safeText(value) {
  return String(value ?? '').trim();
}

function shouldIgnoreOpenTarget(target) {
  return !!target?.closest?.(
    '.attachment-preview__action, [data-attachment-action], [data-ignore-image-viewer="true"], .remove-slot, .remove-btn'
  );
}

function createDefaultMedia({ kind, thumbSrc, thumbAlt, badgeText, badgeHtml } = {}) {
  if (thumbSrc) {
    const img = createElement('img', {
      className: 'attachment-preview__thumb',
      src: thumbSrc,
      alt: thumbAlt || '',
      loading: 'lazy',
      decoding: 'async',
    });

    return img;
  }

  if (badgeHtml) {
    const icon = createElement('span', { className: 'attachment-preview__icon' });
    icon.innerHTML = String(badgeHtml || '');
    return icon;
  }

  const label = safeText(badgeText) || (kind === 'code' ? 'CODE' : kind === 'doc' ? 'DOC' : 'FILE');

  return createElement('span', {
    className: 'attachment-preview__file-badge',
    innerText: label.slice(0, 8),
  });
}

function appendMedia(mediaSlot, media, fallbackOptions) {
  const node = isHTMLElement(media)
    ? media
    : typeof media === 'string' && media.trim()
      ? null
      : createDefaultMedia(fallbackOptions);

  if (node) {
    mediaSlot.appendChild(node);
    return node;
  }

  const htmlNode = createElement('span', { className: 'attachment-preview__icon' });
  htmlNode.innerHTML = String(media || '');
  mediaSlot.appendChild(htmlNode);
  return htmlNode;
}

function createActionButton({ className, ariaLabel, title, icon, onClick }) {
  const button = createElement('button', {
    className,
    type: 'button',
    'aria-label': ariaLabel,
    title,
    'data-attachment-action': 'true',
    'data-ignore-image-viewer': 'true',
  });

  button.innerHTML = icon.trim();

  button.addEventListener('click', (event) => {
    event.preventDefault();
    event.stopPropagation();
    onClick?.(event);
  });

  return button;
}

export function createAttachmentPreview(options = {}) {
  const {
    kind = 'file',
    title = '',
    meta = '',
    media = null,
    thumbSrc = '',
    thumbAlt = '',
    badgeText = '',
    badgeHtml = '',
    onOpen = null,
    onRemove = null,
    openOnClick = true,
    openLabel = 'Visualizar',
    removeLabel = 'Remover',
    removable = typeof onRemove === 'function',
    openable = typeof onOpen === 'function',
    uploadInstance = null,
    file = null,
    fileUID = null,
    objectUrl = '',
    className = '',
    role = '',
    ariaLabel = '',
    attributes = {},
  } = options;

  const normalizedKind = normalizeKind(kind);
  const displayTitle = safeText(title) || 'Arquivo';
  const displayMeta = safeText(meta);

  const root = createElement('div', {
    className: ['attachment-preview', className].filter(Boolean).join(' '),
    'data-kind': normalizedKind,
    title: displayTitle,
    'data-filename': displayTitle,
    ...attributes,
  });

  root.__type = normalizedKind === 'image' ? 'image' : 'file';
  root.__file = file || null;
  root.__fileUID = fileUID || null;

  if (objectUrl) {
    root.__objectUrl = objectUrl;
  }

  const mediaSlot = createElement('div', {
    className: 'attachment-preview__media',
    'aria-hidden': 'true',
  });

  const mediaNode = appendMedia(mediaSlot, media, {
    kind: normalizedKind,
    thumbSrc,
    thumbAlt: thumbAlt || displayTitle,
    badgeText,
    badgeHtml,
  });

  const body = createElement('div', { className: 'attachment-preview__body' });

  const titleEl = createElement('div', {
    className: 'attachment-preview__title',
    innerText: displayTitle,
  });

  const metaEl = createElement('div', {
    className: 'attachment-preview__meta',
    innerText: displayMeta,
  });

  if (!displayMeta) {
    metaEl.hidden = true;
  }

  body.append(titleEl, metaEl);

  const actions = createElement('div', {
    className: 'attachment-preview__actions',
    'aria-hidden': 'false',
  });

  let viewButton = null;
  let removeButton = null;

  function open(event) {
    if (!openable || typeof onOpen !== 'function') return;
    event?.preventDefault?.();
    event?.stopPropagation?.();
    onOpen(root, event);
  }

  function remove(event) {
    if (!removable || typeof onRemove !== 'function') return;
    event?.preventDefault?.();
    event?.stopPropagation?.();
    onRemove(root, event);
  }

  if (openable) {
    viewButton = createActionButton({
      className: 'attachment-preview__action attachment-preview__action--view',
      ariaLabel: openLabel,
      title: openLabel,
      icon: VIEW_ICON_SVG,
      onClick: open,
    });

    actions.appendChild(viewButton);
  }

  if (removable) {
    removeButton = createActionButton({
      className: 'attachment-preview__action attachment-preview__action--remove',
      ariaLabel: removeLabel,
      title: removeLabel,
      icon: REMOVE_ICON_SVG,
      onClick: remove,
    });

    actions.appendChild(removeButton);
  }

  root.append(mediaSlot, body);

  if (openable || removable) {
    root.appendChild(actions);
  }

  if (openable && openOnClick) {
    root.classList.add('attachment-preview--openable');
    root.tabIndex = 0;
    root.setAttribute('role', role || 'button');
    root.setAttribute('aria-label', ariaLabel || `${openLabel}: ${displayTitle}`);

    root.addEventListener('click', (event) => {
      if (shouldIgnoreOpenTarget(event.target)) return;
      open(event);
    });

    root.addEventListener('keydown', (event) => {
      if (event.key !== 'Enter' && event.key !== ' ') return;
      if (shouldIgnoreOpenTarget(event.target)) return;
      open(event);
    });
  } else if (role) {
    root.setAttribute('role', role);
  }

  let progressCleanup = null;

  if (uploadInstance) {
    root.dataset.state = 'uploading';

    const progressContainer = createElement('div', {
      className: 'attachment-preview__progress',
      'aria-hidden': 'true',
    });

    try {
      const { root: progressRoot, cleanup } = connectUploadProgressRing(uploadInstance, {
        ariaLabel: `Upload de ${displayTitle}`,
      });

      progressCleanup = cleanup;

      if (progressRoot) {
        progressRoot.classList.add('upload-progress-ring');
        progressContainer.appendChild(progressRoot);
        mediaSlot.appendChild(progressContainer);
      }
    } catch {}

    const clearUploadingState = () => {
      if (!root.isConnected) return;
      delete root.dataset.state;
    };

    try {
      if (typeof uploadInstance.on === 'function') {
        uploadInstance.on('done', clearUploadingState);
        uploadInstance.on('error', clearUploadingState);
        uploadInstance.on('abort', clearUploadingState);
      }
    } catch {}
  }

  root.__uploadCleanup = () => {
    try { progressCleanup?.(); } catch {}

    const url = root.__objectUrl || objectUrl;
    if (url && String(url).startsWith('blob:')) {
      try { URL.revokeObjectURL(url); } catch {}
    }
  };

  root.__attachmentPreview = {
    root,
    mediaSlot,
    mediaNode,
    body,
    titleEl,
    metaEl,
    actions,
    viewButton,
    removeButton,
    open,
    remove,
    setTitle(nextTitle) {
      const value = safeText(nextTitle) || 'Arquivo';
      titleEl.innerText = value;
      root.title = value;
      root.setAttribute('data-filename', value);
      if (openable && openOnClick) {
        root.setAttribute('aria-label', `${openLabel}: ${value}`);
      }
    },
    setMeta(nextMeta) {
      const value = safeText(nextMeta);
      metaEl.innerText = value;
      metaEl.hidden = !value;
    },
    setMedia(nextMedia) {
      mediaSlot.replaceChildren();
      const nextNode = appendMedia(mediaSlot, nextMedia, {
        kind: normalizedKind,
        thumbSrc,
        thumbAlt: thumbAlt || displayTitle,
        badgeText,
        badgeHtml,
      });
      root.__attachmentPreview.mediaNode = nextNode;
      return nextNode;
    },
    setState(nextState) {
      const value = safeText(nextState);
      if (value) root.dataset.state = value;
      else delete root.dataset.state;
    },
    destroy() {
      root.__uploadCleanup?.();
      root.remove();
    },
  };

  return root;
}