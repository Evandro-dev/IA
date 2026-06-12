// frontend/js/ui/renderers/AttachmentRenderer.js

import { createElement } from '../utils/domUtils.js';
import { createAttachmentCarousel } from '../../components/AttachmentCarousel/AttachmentCarousel.js';
import { normalizeImageSrc } from '../utils/media/normalizeImageSrc.js';

export function renderImage(imgSrc, alt, mime) {
  const src = normalizeImageSrc(imgSrc, { mimeHint: mime });

  const img = createElement('img', {
    src,
    alt: alt || 'Imagem',
    className: 'chat-image',
    loading: 'lazy',
  });

  img.setAttribute('data-open-image-viewer', 'self');
  img.tabIndex = 0;
  img.setAttribute('role', 'button');

  return img;
}

export function renderImageGroup(urls, { mimes } = {}) {
  const arr = Array.isArray(urls) ? urls : [];
  const items = arr.map((src, idx) => ({
    kind: 'image',
    src: normalizeImageSrc(src, { mimeHint: mimes?.[idx] }),
  }));

  return createAttachmentCarousel(items, {
    onImageLoad: null,
    initialIndex: 0,
  });
}

export function renderAttachmentGroup(items) {
  return createAttachmentCarousel(items, {
    onImageLoad: null,
    initialIndex: 0,
  });
}
