import { createPreviewItem } from '../PreviewItem/PreviewItem.js';
import { createArchivePastePreview } from '../ArchivePastePreview/ArchivePastePreview.js';

export function partitionCarouselItems(original = []) {
  const archives = [];
  const images = [];
  const oldToNew = new Array(original.length);

  for (let idx = 0; idx < original.length; idx++) {
    const item = original[idx];
    if (item?.kind === 'image') images.push({ item, old: idx });
    else archives.push({ item, old: idx });
  }

  const list = [];
  for (const { item, old } of archives) {
    oldToNew[old] = list.length;
    list.push(item);
  }
  for (const { item, old } of images) {
    oldToNew[old] = list.length;
    list.push(item);
  }

  return { list, oldToNew };
}

export function createCarouselNodeFactory({
  onImageLoad,
  resolveArchiveSrc,
  ensureAllArchiveSidePanelItems,
  getArchivePanelId,
  onArchivePanelSelect,
} = {}) {
  function makeImageNode(item) {
    const { root: thumbRoot, img } = createPreviewItem({
      src: item?.src || '',
      alt: item?.alt || 'Imagem do anexo',
      removable: false,
      variant: 'carousel',
      openable: true,
      openAttr: 'self',
      uploadInstance: item?.uploadInstance || null,
      file: item?.file || null,
      fileUID: item?.fileUID || null,
    });

    img.classList.add('carousel-img');
    img.decoding = 'async';
    img.draggable = false;

    if (typeof onImageLoad === 'function') {
      img.addEventListener('load', () => {
        try { onImageLoad(); } catch {}
      }, { once: true });
    }

    return thumbRoot;
  }

  function makeArchiveNode(item, realIndex) {
    const shared = {
      onRemove: item?.onRemove,
      uploadInstance: item?.uploadInstance || null,
      beforeOpen: ensureAllArchiveSidePanelItems,
      panelId: getArchivePanelId(realIndex),
      lazyPanelRegistration: true,
      onPanelSelect: () => onArchivePanelSelect(realIndex),
    };

    if (item?.kind === 'code') {
      return createArchivePastePreview(item?.clipId
        ? {
            code: item.code,
            langHint: item.langHint,
            filename: item.filename || '',
            clipId: item.clipId,
            ...shared,
          }
        : {
            code: item.code,
            langHint: item.langHint,
            filename: item.filename || '',
            attachmentId: item?.attachmentId,
            ...shared,
          });
    }

    return createArchivePastePreview({
      file: item?.file || null,
      src: resolveArchiveSrc(item),
      mime: item?.mime || (item?.file?.type || ''),
      filename: item?.filename || (item?.file?.name || 'Documento'),
      attachmentId: item?.attachmentId,
      ...shared,
    });
  }

  function makeFallbackNode(item) {
    const box = document.createElement('div');
    box.className = 'carousel-fallback';
    box.textContent = `Anexo invalido: ${String(item?.kind || 'unknown')}`;
    return box;
  }

  function renderNodeForItem(item, realIndex) {
    if (item?.kind === 'image') return makeImageNode(item);
    if (item?.kind === 'code' || item?.kind === 'doc') return makeArchiveNode(item, realIndex);
    return makeFallbackNode(item);
  }

  function makeCell(node, kind, realIndex, copyIndex) {
    const cell = document.createElement('div');
    cell.className = 'carousel-cell';
    cell.setAttribute('data-kind', kind || 'unknown');
    cell.setAttribute('data-real-index', String(realIndex));
    cell.setAttribute('data-copy-index', String(copyIndex));
    cell.appendChild(node);
    return cell;
  }

  return {
    renderNodeForItem,
    makeCell,
  };
}
