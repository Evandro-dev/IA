// frontend/js/utils/files/rules.js

export const DEFAULT_MAX_TOTAL_FILES = 10;
export const DEFAULT_MAX_FILE_SIZE = 25 * 1024 * 1024;
export const DEFAULT_MAX_IMAGE_SIZE = DEFAULT_MAX_FILE_SIZE;

export const ALLOWED_IMAGE_TYPES = Object.freeze([]);

export const ERROR_CODES = Object.freeze({
  TOO_MANY: 'too_many_files',
  INVALID: 'invalid_file',
  UNSUPPORTED: 'unsupported_type',
  BLOCKED: 'blocked_type',
  NAME_TOO_LONG: 'name_too_long',
  TOTAL_BYTES_EXCEEDED: 'total_bytes_exceeded'
});

/**
 * @typedef {Object} RulesConfig
 * @property {number} maxTotal
 * @property {number} maxSize
 * @property {number} [maxName]
 * @property {number} [maxTotalBytes]
 * @property {Set<string>} allowedTypes
 * @property {Set<string>} [deniedTypes]
 */

export function makeRulesConfig(opts = {}, domNode) {
  const data = (domNode && domNode.dataset) || {};

  const maxTotal = numberOr(opts.maxTotal) ?? numberOr(data.maxFiles) ?? DEFAULT_MAX_TOTAL_FILES;
  const maxSize = numberOr(opts.maxSize) ?? numberOr(data.maxSize) ?? DEFAULT_MAX_FILE_SIZE;
  const maxName = numberOr(opts.maxName) ?? numberOr(data.maxName) ?? 255;
  const maxTotalBytes = numberOr(opts.maxTotalBytes) ?? numberOr(data.maxTotalBytes) ?? undefined;

  const allowedFromOpts = toArray(opts.allowed || opts.allowedTypes);
  const allowedFromData = parseCSV(data.allowedTypes);
  const allowed = normalizePatternSet(allowedFromOpts.length ? allowedFromOpts : (allowedFromData.length ? allowedFromData : []));

  const deniedFromOpts = toArray(opts.denied || opts.deniedTypes);
  const deniedFromData = parseCSV(data.deniedTypes);
  const denied = normalizePatternSet(deniedFromOpts.length ? deniedFromOpts : deniedFromData);

  return {
    maxTotal: clampInt(maxTotal, 1, 50),
    maxSize: clampInt(maxSize, 10 * 1024, 5 * 1024 * 1024 * 1024),
    maxName: clampInt(maxName, 16, 512),
    maxTotalBytes: numberOr(maxTotalBytes),
    allowedTypes: allowed,
    deniedTypes: denied
  };
}

// ---------- utils ----------
function numberOr(v) { const n = typeof v === 'string' ? Number(v) : v; return Number.isFinite(n) ? n : undefined; }
function parseCSV(csv) { if (!csv || typeof csv !== 'string') return []; return csv.split(',').map(s=>s.trim()).filter(Boolean); }
function toArray(x) { return Array.isArray(x) ? x : x ? [x] : []; }
function clampInt(n, min, max) { return Math.max(min, Math.min(max, Math.round(n))); }

function normalizePatternSet(list) {
  const out = new Set();
  for (let s of list) {
    if (!s) continue;
    s = String(s).toLowerCase().trim();
    if (!s) continue;
    if (!s.includes('/') && !s.startsWith('.')) s = '.' + s;
    if (s.startsWith('*.')) s = s.slice(1);
    out.add(s);
  }
  return out;
}

function mediaTypeOf(type='') { const t = String(type||'').toLowerCase(); const [major, minor] = t.split('/'); return { major: major||'', minor: minor||'' }; }
function extOfName(name='') { const n = String(name||'').toLowerCase(); if (n==='dockerfile') return 'dockerfile'; if (n==='makefile') return 'makefile'; const i=n.lastIndexOf('.'); return i>=0?n.slice(i+1):''; }
function extFromMime(mime='') {
  const m = String(mime).toLowerCase();
  if (m.includes('pdf')) return 'pdf';
  if (m.includes('csv')) return 'csv';
  if (m.includes('json')) return 'json';
  if (m.includes('xml')) return 'xml';
  if (m.includes('plain')) return 'txt';
  if (m.includes('msword')) return 'doc';
  if (m.includes('word')) return 'docx';
  if (m.includes('presentation') && m.includes('powerpoint')) return 'pptx';
  if (m.includes('powerpoint')) return 'ppt';
  if (m.includes('spreadsheet') || m.includes('excel')) return 'xlsx';
  if (m.includes('zip')) return 'zip';
  if (m.includes('rtf')) return 'rtf';
  if (m.includes('html')) return 'html';
  if (m.includes('markdown')) return 'md';
  return 'bin';
}

export function sanitizeFilename(name='', fallback='arquivo') {
  let n = String(name||'');
  n = n.replace(/[\u0000-\u001F\u007F]/g, '');
  n = n.replace(/[\\/:*?"<>|]/g, ' ');
  n = n.trim().replace(/\s+/g, ' ');
  if (!n) n = fallback;
  return n.slice(0, 255);
}

export function generatePastedFilename(ext='png') {
  const ts = new Date().toISOString().replace(/[:.]/g,'-');
  const rnd = (() => {
    try {
      const a = new Uint8Array(6);
      crypto.getRandomValues(a);
      const alphabet='abcdefghijklmnopqrstuvwxyz234567';
      let s=''; for (const b of a) s += alphabet[b & 31];
      return s;
    } catch { return Math.random().toString(36).slice(2,8); }
  })();
  const cleanExt = String(ext||'bin').replace(/^\.+/,'');
  return `colagem-${ts}-${rnd}.${cleanExt}`;
}

export function normalizePastedBlob(blob, fallbackExt='bin') {
  const type = blob.type || 'application/octet-stream';
  const ext = extFromMime(type) || fallbackExt;
  const name = (blob instanceof File && blob.name) ? blob.name : generatePastedFilename(ext);
  const safe = sanitizeFilename(name, `colagem.${ext}`);
  return (blob instanceof File) ? blob : new File([blob], safe, { type });
}

// ---------- validações unitárias ----------
function patternMatchesFile(pat, fileType, fileName) {
  if (!pat) return false;
  if (pat.startsWith('.')) {
    const ext = '.' + extOfName(fileName);
    return ext === pat;
  }
  const { major, minor } = mediaTypeOf(fileType);
  const [pMajor, pMinor] = String(pat).split('/');
  const majorOk = (pMajor === '*' || pMajor === major);
  const minorOk = (pMinor === '*' || pMinor === minor);
  return majorOk && minorOk;
}

export function isAllowedType(file, cfg) {
  const type = String(file?.type || '').toLowerCase();
  const name = String(file?.name || '');
  const denied = cfg?.deniedTypes;
  if (denied && denied.size > 0) {
    for (const pat of denied) if (patternMatchesFile(pat, type, name)) return false;
  }
  const allowed = cfg?.allowedTypes;
  if (!allowed || allowed.size === 0) return true;
  for (const pat of allowed) if (patternMatchesFile(pat, type, name)) return true;
  return false;
}

export function isUnderSizeLimit(file, cfg) {
  return typeof file.size === 'number' && file.size <= cfg.maxSize;
}

export function validateFile(file, cfg) {
  if (!file || typeof file.type !== 'string' || typeof file.size !== 'number') {
    return { ok: false, code: ERROR_CODES.INVALID, reason: 'Estrutura de arquivo inválida' };
  }
  const safeName = sanitizeFilename(file.name || '');
  if (cfg.maxName && safeName.length > cfg.maxName) {
    return { ok: false, code: ERROR_CODES.NAME_TOO_LONG, reason: `Nome muito longo (${safeName.length} > ${cfg.maxName})` };
  }
  if (!isAllowedType(file, cfg)) {
    return { ok: false, code: ERROR_CODES.UNSUPPORTED, reason: `Tipo não permitido: ${file.type || '(desconhecido)'}` };
  }
  if (!isUnderSizeLimit(file, cfg)) {
    return { ok: false, code: ERROR_CODES.INVALID, reason: `Arquivo excede o limite: ${file.size} > ${cfg.maxSize}` };
  }
  return { ok: true };
}

// ---------- lote ----------
export function validateBatch({ currentFiles = [], incomingFiles = [], cfg }) {
  const accepted = [], rejected = [];
  const existing = Array.isArray(currentFiles) ? currentFiles : [];
  const incoming = Array.isArray(incomingFiles) ? incomingFiles : [];
  let slotsLeft = Math.max(0, cfg.maxTotal - existing.length);
  let limitHit = false;
  let totalBytes = existing.reduce((acc, f) => acc + (f.size || 0), 0);

  for (const file of incoming) {
    const unit = validateFile(file, cfg);
    if (!unit.ok) { rejected.push({ file, code: unit.code, reason: unit.reason }); continue; }
    
    if (slotsLeft <= 0) { rejected.push({ file, code: ERROR_CODES.TOO_MANY, reason: 'Limite de anexos atingido' }); limitHit = true; continue; }
    if (Number.isFinite(cfg.maxTotalBytes) && totalBytes + file.size > cfg.maxTotalBytes) {
      rejected.push({ file, code: ERROR_CODES.TOTAL_BYTES_EXCEEDED, reason: 'Tamanho total do lote excedido' }); continue;
    }
    
    accepted.push(file);
    totalBytes += file.size || 0;
    slotsLeft -= 1;
  }
  
  return { accepted, rejected, slotsLeft, limitHit };
}

// ---------- helpers síntese ----------
export function groupRejections(rejected) {
  const out = {};
  for (const r of rejected) {
    const key = r.code || ERROR_CODES.INVALID;
    if (!out[key]) out[key] = { count: 0, samples: [] };
    out[key].count += 1;
    if (r.file && r.file.name && out[key].samples.length < 3) out[key].samples.push(r.file.name);
  }
  return out;
}

export function filesFromClipboardItems(items, cfg) {
  const files = [];
  if (!items) return files;
  for (const item of items) {
    if (!item || item.kind !== 'file') continue;
    const blob = item.getAsFile?.();
    if (!blob) continue;
    const file = normalizePastedBlob(blob, 'bin');
    const unit = validateFile(file, cfg);
    if (unit.ok) {
      files.push(file);
    }
  }
  return files;
}

export const CODE_FILE_EXTS = Object.freeze(new Set([
  'js','mjs','cjs','ts','tsx','jsx',
  'py','rb','php','java','kt','kts',
  'go','rs','c','h','cpp','hpp','cs',
  'sh','bash','zsh','ps1','sql','yaml','yml','toml','ini',
  'json','xml','html','css','scss','less','md','txt',
  'env','gradle','dart','lua','r','pl','vue','svelte',
  'dockerfile','makefile'
]));

function looksTextLikeMime(type='') {
  const t = String(type).toLowerCase();
  if (!t) return false;
  if (t.startsWith('text/')) return true;
  return (
    t.includes('javascript') ||
    t.includes('json') ||
    t.includes('xml') ||
    t.includes('yaml') ||
    t.includes('x-sh') || t.includes('shell') ||
    t.includes('x-python') ||
    t.includes('x-c++') || t.includes('x-c') ||
    t.includes('x-java') ||
    t.includes('x-go') ||
    t.includes('x-rust') ||
    t.includes('x-sql') ||
    t.includes('markdown')
  );
}

export function isProbablyCodeFile(file) {
  if (!file) return false;
  const type = String(file.type || '').toLowerCase();
  if (looksTextLikeMime(type)) return true;
  const name = String(file.name || '').toLowerCase();
  if (name === 'dockerfile' || name === 'makefile') return true;
  const ext = extOfName(name);
  return CODE_FILE_EXTS.has(ext);
}

export function validateBeforeSubmit(files, cfg) {
  const total = Array.isArray(files) ? files.length : 0;
  if (total === 0) return { ok: false, code: ERROR_CODES.INVALID, reason: 'Nenhum arquivo para enviar' };
  if (total > cfg.maxTotal) {
    return { ok: false, code: ERROR_CODES.TOO_MANY, reason: `Quantidade de arquivos (${total}) excede o limite (${cfg.maxTotal})`, overflow: total - cfg.maxTotal };
  }
  if (Number.isFinite(cfg.maxTotalBytes)) {
    const sum = files.reduce((acc, f) => acc + (f.size || 0), 0);
    if (sum > cfg.maxTotalBytes) return { ok: false, code: ERROR_CODES.TOTAL_BYTES_EXCEEDED, reason: 'Tamanho total do lote excedido' };
  }
  for (const f of files) {
    const unit = validateFile(f, cfg);
    if (!unit.ok) return { ok: false, code: unit.code, reason: unit.reason };
  }
  return { ok: true };
}