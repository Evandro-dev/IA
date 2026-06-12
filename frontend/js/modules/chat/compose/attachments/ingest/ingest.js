// ingest.js
import {
  getCurrentFiles,
  getCurrentCodeClips,
  setCurrentFiles,
  addCodeClip,
} from '../state/FilesState.js';

import { showToast } from '../../../../../utils/feedback/toast.js';
import { getErrorInfo } from '../../../../../utils/feedback/errorMapper.js';

import {
  makeRulesConfig,
  validateBatch,
  validateBeforeSubmit,
  groupRejections,
  filesFromClipboardItems,
  ERROR_CODES,
} from '../../../../../utils/files/rules.js';

import { telemetry } from '../../../telemetry/telemetry.js';
import { resolveFormat } from '../../../ui/utils/attachments/attachmentFormat.js';
import { createClipFile, createClipFiles } from '../shared/clipFile.js';

function shortHash(s) {
  let h = 5381;
  for (let i = 0; i < s.length; i++) h = ((h << 5) + h) ^ s.charCodeAt(i);
  return (h >>> 0).toString(36).slice(0, 6);
}

export function ingestFiles(incomingFiles, sourceEl, dom = {}) {
  telemetry.emit?.('ingest.files.start', { count: incomingFiles?.length });

  const cfg = makeRulesConfig({}, sourceEl);
  if (!Array.isArray(incomingFiles) || incomingFiles.length === 0) {
    telemetry.emit?.('ingest.files.empty', {});
    return { accepted: [], rejected: [], limitHit: false, cfg };
  }

  const current = getCurrentFiles();
  let { accepted, rejected, limitHit } = validateBatch({ currentFiles: current, incomingFiles, cfg });

  telemetry.emit?.('ingest.files.validated', {
    accepted: accepted.length,
    rejected: rejected.length,
    limitHit,
  });

  for (const f of accepted) {
    telemetry.emit?.('ingest.file.adding', { name: f.name, size: f.size, type: f.type });
  }

  setCurrentFiles([...current, ...accepted]);
  telemetry.emit?.('ingest.preview.syncing', {
    totalFiles: accepted.length,
    hasPreviewElement: !!dom.filePreview,
  });

  if (rejected.length) {
    telemetry.emit?.('ingest.files.rejected', { count: rejected.length });
    _emitGroupedToasts(rejected);
  }

  telemetry.emit?.('ingest.files.complete', { accepted: accepted.length });
  return { accepted, rejected, limitHit, cfg };
}

export function ingestFromClipboard(items, sourceEl, dom = {}) {
  const cfg = makeRulesConfig({}, sourceEl);
  if (!items || items.length === 0) return { accepted: [], rejected: [], limitHit: false, cfg };

  const incoming = filesFromClipboardItems(items, cfg);
  if (!incoming.length) return { accepted: [], rejected: [], limitHit: false, cfg };

  return { ...ingestFiles(incoming, sourceEl, dom), cfg };
}

export function ingestCodeSnippet(codeText, dom = {}, meta = {}) {
  if (!codeText || typeof codeText !== 'string') return { id: '' };

  const langHint = meta.lang || undefined;
  const fmt = resolveFormat({
    kind: 'code',
    language: langHint || 'txt',
    filename: meta.filename || '',
    mime: 'text/plain',
    title: '',
  });
  const ext = fmt.ext || 'txt';

  const autoName = `clip-${shortHash(codeText)}.${ext}`;
  const filename = (meta.filename && meta.filename.trim()) || autoName;

  const clipId = meta.id || String(Date.now() + Math.random());
  const clip = {
    id: clipId,
    kind: 'code',
    text: codeText,
    langHint,
    source: meta.source || 'paste',
    filename,
  };

  const cfg = makeRulesConfig({}, dom.fileInput);
  const validationFiles = [
    ...getCurrentFiles(),
    ...createClipFiles(getCurrentCodeClips()),
    createClipFile(clip),
  ];
  const check = validateBeforeSubmit(validationFiles, cfg);

  if (!check.ok) {
    const status = check.code === ERROR_CODES.TOO_MANY ? 413 : 422;
    const { message, type, debug } = getErrorInfo(check.code, status);
    showToast({ message: `${debug} - ${message}`, type, duration: 3200 });
    telemetry.emit?.('ingest.code.rejected', {
      code: check.code,
      filename,
      reason: check.reason,
    });
    return { id: '' };
  }

  addCodeClip(clip);

  if ((meta.source || 'paste') === 'paste') {
    showToast({
      message: `Colado como código${langHint ? ` (${langHint})` : ''} — ${filename}`,
      type: 'info',
      duration: 1800,
    });
  }

  return { id: clipId, langHint, source: meta.source || 'paste', filename };
}

function _emitGroupedToasts(rejected) {
  const groups = groupRejections(rejected);

  for (const [code, info] of Object.entries(groups)) {
    if (code === ERROR_CODES.DUPLICATE) {
      const sample = info.samples.length ? ` (${info.samples.join(', ')})` : '';
      showToast({ message: `Arquivo(s) já adicionado(s)${sample}.`, type: 'info', duration: 2500 });
      continue;
    }

    const status = code === ERROR_CODES.TOO_MANY ? 413 : 422;
    const { message, type, debug } = getErrorInfo(code, status);
    const suffix = info.samples.length ? ` [ex.: ${info.samples.join(', ')}]` : '';
    showToast({ message: `${debug} — ${message}${suffix}`, type, duration: 3200 });
  }
}

export default ingestFiles;
