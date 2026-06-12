import { createCodeBlock } from '../CodeBlock/CodeBlock.js';
import { getSidePanelHost } from '../SidePanel/SidePanelHost.js';
import { createDocViewer } from '../DocViewer/DocViewer.js';
import { detectLanguage } from '../../../../modules/chat/lib/lang/detector.js';
import { createDocBadgeSvg, readBlobAsText } from './archivePastePreviewHelpers.js';

export function createArchiveSidePanelController({
  itemKind,
  canonicalId,
  displayName,
  badgeText,
  isCode,
  code,
  langHint,
  fromName,
  langDetected,
  file,
  blobSrc,
  mimeFinal,
  beforeOpen,
  lazyPanelRegistration = false,
  onPanelSelect = null,
} = {}) {
  const host = getSidePanelHost();
  const tabIconSvg = createDocBadgeSvg(badgeText, 16);

  const itemHandle = host.registerItem({
    kind: itemKind,
    id: canonicalId,
    title: displayName,
    icon: tabIconSvg,
    priority: isCode ? 10 : 5,
    onSelect: onPanelSelect,
  });

  function makeNode() {
    if (isCode) {
      if (typeof code === 'string') {
        const language =
          detectLanguage(String(code ?? ''), String(langHint || '').trim() || fromName) ||
          (langDetected || 'txt');
        return createCodeBlock({ code: String(code ?? ''), lang: language });
      }

      const block = createCodeBlock({ code: 'Carregando...', lang: langDetected || 'txt' });

      Promise.resolve()
        .then(async () => String(await readBlobAsText(file, blobSrc) ?? ''))
        .then((text) => {
          const language =
            detectLanguage(text, String(langHint || '').trim() || fromName) ||
            (langDetected || 'txt');
          block.setLanguage?.(language);
          block.setCodeText?.(text);
          block.highlight?.();
        })
        .catch(() => {
          block.setCodeText?.('Nao foi possivel ler o conteudo do arquivo.');
        });

      return block;
    }

    return createDocViewer({ src: blobSrc, mime: mimeFinal, name: displayName });
  }

  itemHandle.prepare?.(makeNode);
  if (lazyPanelRegistration && itemKind === 'panel') {
    itemHandle.close?.();
  }

  function openInSidebar() {
    try { beforeOpen?.(); } catch {}
    itemHandle.open?.(makeNode);
  }

  return {
    openInSidebar,
    ensureSidePanelItem() {
      try { itemHandle.prepare?.(makeNode); } catch {}
    },
    getTenantId() {
      return itemHandle.getTenantId?.() || '';
    },
  };
}
