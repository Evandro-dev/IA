// frontend/js/ui/utils/attachments/attachmentFormat.js
//
// Fonte única para resolver: language, ext, mime, label e nome default
// - Reusa detector.js para language/ext
// - Centraliza mime -> ext e fallbacks

import {
  normalizeLanguage,
  extFromLanguage,
  languageFromFilename,
} from '../../../lib/lang/detector.js';

/** @typedef {'code'|'doc'|'image'|'unknown'} AttachmentKind */

const MIME_TO_EXT = new Map([
  ['application/pdf', 'pdf'],
  ['text/csv', 'csv'],
  ['text/plain', 'txt'],

  // Word
  ['application/msword', 'doc'],
  ['application/vnd.ms-word', 'doc'],
  ['application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'docx'],

  // PowerPoint
  ['application/vnd.ms-powerpoint', 'ppt'],
  ['application/vnd.openxmlformats-officedocument.presentationml.presentation', 'pptx'],

  // Excel
  ['application/vnd.ms-excel', 'xls'],
  ['application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'xlsx'],

  // Zip
  ['application/zip', 'zip'],

  // Imagens
  ['image/png', 'png'],
  ['image/jpeg', 'jpg'],
  ['image/jpg', 'jpg'],
  ['image/webp', 'webp'],
  ['image/gif', 'gif'],
  ['image/svg+xml', 'svg'],
]);

// Labels preferidos (quando o token final for "linguagem" ou ext especial)
const TOKEN_TO_LABEL = new Map([
  // linguagens normalizadas (detector)
  ['javascript', 'JS'],
  ['typescript', 'TS'],
  ['tsx', 'TSX'],
  ['jsx', 'JSX'],
  ['python', 'PY'],
  ['bash', 'SH'],
  ['yaml', 'YAML'],
  ['markdown', 'MD'],
  ['xml', 'XML'],
  ['json', 'JSON'],
  ['sql', 'SQL'],

  // extensões comuns (caso venha ext direto)
  ['js', 'JS'],
  ['ts', 'TS'],
  ['tsx', 'TSX'],
  ['jsx', 'JSX'],
  ['py', 'PY'],
  ['sh', 'SH'],
  ['yml', 'YAML'],
  ['yaml', 'YAML'],
  ['md', 'MD'],
  ['json', 'JSON'],
  ['sql', 'SQL'],
  ['xml', 'XML'],
]);

function safeUpperToken(s, max = 8, fallback = 'DOC') {
  const t = String(s || '').replace(/[^A-Za-z0-9+._-]/g, '').slice(0, max);
  return t ? t.toUpperCase() : fallback;
}

function extFromFilename(filename) {
  const name = String(filename || '').trim();
  if (!name.includes('.')) return '';
  const ext = name.split('.').pop();
  if (!ext) return '';
  const clean = ext.toLowerCase().replace(/[^a-z0-9+._-]/g, '');
  return clean.slice(0, 12);
}

function extFromMime(mime) {
  const m = String(mime || '').trim().toLowerCase();
  if (!m) return '';

  const direct = MIME_TO_EXT.get(m);
  if (direct) return direct;

  if (!m.includes('/')) return '';
  const sub = m.split('/')[1] || '';

  if (sub.includes('pdf')) return 'pdf';
  if (sub.includes('csv')) return 'csv';
  if (sub.includes('plain')) return 'txt';
  if (sub.includes('msword')) return 'doc';
  if (sub.includes('word')) return 'docx';
  if (sub.includes('presentation') && sub.includes('powerpoint')) return 'pptx';
  if (sub.includes('powerpoint')) return 'ppt';
  if (sub.includes('spreadsheet') || sub.includes('excel')) return 'xlsx';
  if (sub.includes('zip')) return 'zip';

  return sub.replace(/[^a-z0-9]/g, '').slice(0, 6);
}

function nowTimestampForName() {
  return new Date().toISOString().slice(11, 19).replace(/:/g, '-');
}

function defaultNameForCode(ext = 'txt') {
  const e = String(ext || 'txt').toLowerCase();
  return `code_${nowTimestampForName()}.${e || 'txt'}`;
}

function defaultNameForDoc(ext = '') {
  const e = String(ext || '').toLowerCase();
  const type = e ? `_${e}` : '';
  return `doc${type}_${nowTimestampForName()}${e ? '.' + e : ''}`;
}

function defaultNameForImage(ext = 'png') {
  const e = String(ext || 'png').toLowerCase();
  return `image_${nowTimestampForName()}.${e}`;
}

function resolveLanguage({ language, filename }) {
  const l = normalizeLanguage(language || '');
  if (l && l !== 'txt') return l;

  const fromFile = languageFromFilename(filename);
  return fromFile ? normalizeLanguage(fromFile) : null;
}

/**
 * Resolve "ext" com prioridade:
 * - code: filename -> language -> mime
 * - outros: mime -> filename -> language
 */
function resolveExt({ kind = 'unknown', language, filename, mime }) {
  const k = String(kind || 'unknown');

  const extF = extFromFilename(filename);
  const extM = extFromMime(mime);
  const lang = normalizeLanguage(language || '');

  if (k === 'code') {
    if (extF) return extF;
    if (lang && lang !== 'txt') return extFromLanguage(lang) || 'txt';
    return extM || 'txt';
  }

  if (extM) return extM;
  if (extF) return extF;
  if (lang && lang !== 'txt') return extFromLanguage(lang) || '';
  return '';
}

function resolveLabel({ kind, ext, language }) {
  const k = String(kind || 'unknown');

  if (k === 'code') {
    const token = String(ext || '').toLowerCase() || normalizeLanguage(language || 'txt');
    if (token && token !== 'txt') return TOKEN_TO_LABEL.get(token) || safeUpperToken(token, 6, 'TXT');
    return 'TXT';
  }

  if (k === 'image') {
    const token = String(ext || '').toLowerCase();
    return token ? safeUpperToken(token, 8, 'IMG') : 'IMG';
  }

  // doc/unknown
  const token = String(ext || '').toLowerCase();
  return token ? safeUpperToken(token, 8, 'DOC') : 'DOC';
}

function resolveFinalName({ kind = 'unknown', title, filename, ext }) {
  const t = String(title || '').trim();
  if (t) return t;

  const f = String(filename || '').trim();
  if (f) return f;

  const k = String(kind || 'unknown');
  if (k === 'code') return defaultNameForCode(ext || 'txt');
  if (k === 'image') return defaultNameForImage(ext || 'png');

  return defaultNameForDoc(ext || '');
}

/**
 * @returns {{kind: AttachmentKind, language: string|null, ext: string, mime: string, label: string, defaultName: string}}
 */
export function resolveFormat(input = {}) {
  const kind = /** @type {AttachmentKind} */ (input.kind || 'unknown');
  const filename = String(input.filename || '');
  const title = String(input.title || '');
  const mime = String(input.mime || '');

  const language = resolveLanguage({ language: input.language, filename });
  const ext = resolveExt({ kind, language, filename, mime });
  const label = resolveLabel({ kind, ext, language });
  const defaultName = resolveFinalName({ kind, title, filename, ext });

  return { kind, language, ext, mime, label, defaultName };
}
