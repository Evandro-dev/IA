import { formatBytes } from '../../../../utils/format/formatFileSize.js';
import { createAttachmentPreview } from '../AttachmentPreview/AttachmentPreview.js';
import {
  createDocBadgeSvg,
  resolveArchivePreviewModel,
} from './archivePastePreviewHelpers.js';
import { createArchiveSidePanelController } from './archivePastePreviewSidePanel.js';

export function createArchivePastePreview(options = {}) {
  const {
    code,
    langHint = '',
    file,
    src,
    mime,
    filename = '',
    clipId = '',
    attachmentId = '',
    title = '',
    onRemove,
    uploadInstance = null,
    openOnClick = false,
    beforeOpen = null,
    panelId = '',
    lazyPanelRegistration = false,
    onPanelSelect = null,
  } = options;

  const model = resolveArchivePreviewModel({
    code,
    langHint,
    file,
    mime,
    filename,
    clipId,
    attachmentId,
    title,
    panelId,
  });

  let createdObjectUrl = null;
  let blobSrc = src || '';

  if (!blobSrc && file instanceof Blob) {
    createdObjectUrl = URL.createObjectURL(file);
    blobSrc = createdObjectUrl;
  }

  const sidePanel = createArchiveSidePanelController({
    itemKind: model.itemKind,
    canonicalId: model.canonicalId,
    displayName: model.displayName,
    badgeText: model.badgeText,
    isCode: model.isCode,
    code,
    langHint,
    fromName: model.fromName,
    langDetected: model.langDetected,
    file,
    blobSrc,
    mimeFinal: model.mimeFinal,
    beforeOpen,
    lazyPanelRegistration,
    onPanelSelect,
  });

  let sizeText = '';

  if (file && typeof file.size === 'number') {
    sizeText = formatBytes(file.size);
  } else if (uploadInstance?.file && typeof uploadInstance.file.size === 'number') {
    sizeText = formatBytes(uploadInstance.file.size);
  }

  const root = createAttachmentPreview({
    kind: model.isCode ? 'code' : 'doc',
    title: model.displayName,
    meta: sizeText,
    badgeText: model.badgeText,

    // Aqui estava o problema:
    // antes: createDocBadgeSvg(model.badgeText, 44)
    // agora passa o estado code para o SVG.
    badgeHtml: createDocBadgeSvg(model.badgeText, 44, {
      isCode: model.isCode,
    }),

    file,
    objectUrl: createdObjectUrl,
    uploadInstance,
    openOnClick,
    openLabel: 'Visualizar',
    removeLabel: 'Remover',
    onOpen: () => {
      sidePanel.openInSidebar();
    },
    onRemove: typeof onRemove === 'function'
      ? () => onRemove(root)
      : null,
    attributes: {
      ...(model.isCode
        ? { 'data-lang': model.badgeText }
        : { 'data-ext': model.badgeText }),
    },
  });

  root.__objectUrl = createdObjectUrl || '';
  root.__file = file || null;
  root.__type = model.isClip ? 'clip' : 'file';

  root.__ensureSidePanelItem = () => {
    sidePanel.ensureSidePanelItem();
  };

  root.__sidePanelTenantId = sidePanel.getTenantId();

  return root;
}