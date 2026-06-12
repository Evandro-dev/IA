import { formatBytes } from '../../../../utils/format/formatFileSize.js';
import { createAttachmentPreview } from '../AttachmentPreview/AttachmentPreview.js';
import { openImageViewer } from '../ImageViewer/ImageViewerHost.js';

function resolveImageOpenSrc({ src, openAttr, img }) {
  const attr = String(openAttr || '').trim();

  if (attr && attr !== 'self') {
    return attr;
  }

  if (src) {
    return src;
  }

  if (img?.src) {
    return img.src;
  }

  return '';
}

export function createPreviewItem({
  src = '',
  alt = 'Preview',
  removable = true,
  onRemove,
  openable = true,
  openAttr = 'self',
  variant,
  uploadInstance = null,
  file = null,
  fileUID = null,
} = {}) {
  const img = document.createElement('img');
  img.src = src;
  img.alt = alt;
  img.loading = 'lazy';
  img.decoding = 'async';
  img.className = 'attachment-preview__thumb';

  const meta = file && typeof file.size === 'number'
    ? formatBytes(file.size)
    : '';

  const root = createAttachmentPreview({
    kind: 'image',
    title: alt || file?.name || 'Imagem',
    meta,
    media: img,
    file,
    fileUID,
    objectUrl: src && src.startsWith('blob:') ? src : '',
    uploadInstance,
    className: [
      variant ? `attachment-preview--${variant}` : '',
      openable ? 'is-openable' : '',
    ].filter(Boolean).join(' '),
    openOnClick: openable,
    openLabel: 'Visualizar imagem',
    removeLabel: 'Remover imagem',
    onOpen: openable
      ? () => {
          const viewerSrc = resolveImageOpenSrc({ src, openAttr, img });
          if (viewerSrc) openImageViewer(viewerSrc);
        }
      : null,
    onRemove: removable && typeof onRemove === 'function'
      ? () => onRemove(root)
      : null,
  });

  root.__file = file || null;
  root.__fileUID = fileUID || null;
  root.__type = 'image';

  return { root, img };
}