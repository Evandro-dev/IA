// frontend/js/ui/renderers/CodeRenderer.js

import { createArchivePastePreview } from '../../components/ArchivePastePreview/ArchivePastePreview.js';
import { parseFences } from '../../components/CodeBlock/CodeBlock.js';
import { shouldPreviewRawCode, detectLanguage } from '../utils/contentDetector.js';

export function renderCodePreviews(wrapper, raw, source = 'assistant') {
  const fences = parseFences(raw);

  if (fences.length) {
    fences.forEach(({ lang, body }) => {
      const preview = createArchivePastePreview({
        code: body,
        langHint: lang,
        source,
      });
      wrapper.appendChild(preview);
    });
    return true;
  }

  if (shouldPreviewRawCode(raw)) {
    const preview = createArchivePastePreview({
      code: raw,
      langHint: detectLanguage(raw),
      source,
    });
    wrapper.appendChild(preview);
    return true;
  }

  return false;
}