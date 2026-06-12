// frontend/js/ui/utils/contentDetector.js

import {
  stripPrologue,
  looksLikeHtmlCode,
  detectLanguage
} from '../../lib/lang/detector.js';

export function shouldPreviewRawCode(raw) {
  const probe = stripPrologue(String(raw ?? ''));
  if (!probe) return false;
  if (looksLikeHtmlCode(probe)) return true;
  if (/\n/.test(probe) && /[{<>()=\[\]:;]|=>/.test(probe)) {
    const lang = detectLanguage(raw);
    return lang && lang !== 'txt';
  }
  return false;
}

export { stripPrologue, looksLikeHtmlCode, detectLanguage };