// frontend/js/modules/chat/compose/attachments/handlers/paste/handlePaste.js
// Ctrl+V no composer:
// - IMAGENS do clipboard → delega para ingest (regra única)
// - TEXTO “codey”        → vira code clip
// - Texto comum          → segue para o textarea

import { ingestCodeSnippet, ingestFromClipboard } from '../../ingest/ingest.js';
import {
  detectLanguage,
  looksLikeHtmlCode,
  stripPrologue
} from '../../../../lib/lang/detector.js';

export function handlePaste(event) {
  if (event.processed) return;
  event.processed = true;

  const dom = window.__chatDomRefs || {};
  const dt  = event.clipboardData || window.clipboardData;

  let blocked = false;

  // =========================
  // 1) Itens de clipboard → arquivos (imagens) via ingest central
  // =========================
  const items = dt?.items;
  if (items && items.length) {
    const { accepted, rejected } = ingestFromClipboard(items, dom.fileInput, dom);
    if ((accepted && accepted.length) || (rejected && rejected.length)) {
      blocked = true; // já processamos algo (preview foi atualizado pela ingest)
    }
  }

  // =========================
  // 2) Texto: se for “codey”, vira code clip
  // =========================
  const text = dt?.getData && dt.getData('text/plain') || '';
  // Limiar configurável via data-attr; fallback 64
  const minChars = Number(document.body?.dataset?.minCodePasteChars || 64);

  if (!blocked && text && text.length >= minChars) {
    const lang  = detectLanguage(text);
    const looksCode = (lang && lang !== 'txt') || looksLikeHtmlCode(stripPrologue(text));

    if (looksCode) {
      ingestCodeSnippet(text, dom, { lang, source: 'paste' });
      blocked = true;
    }
  }

  if (blocked) event.preventDefault();
}
