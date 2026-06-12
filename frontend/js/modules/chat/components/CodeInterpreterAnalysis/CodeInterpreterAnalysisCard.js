import { createElement } from '../../../../core/dom.js';
import { createCodeBlock } from '../CodeBlock/CodeBlock.js';
import { getSidePanelHost } from '../SidePanel/SidePanelHost.js';
import { createDocViewer } from '../DocViewer/DocViewer.js';
import { createDocBadgeSvg } from '../ArchivePastePreview/archivePastePreviewHelpers.js';
import {
  bindGeneratedFileDownload,
  buildContainerFileDownloadUrl,
  extractSandboxLinksFromText,
  filenameFromSandboxHref,
  resolveCodeInterpreterContainerId,
} from '../../ui/messages/generatedFileLinks.js';

const CHEVRON_ICON = `
<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" aria-hidden="true" viewBox="0 0 24 24" fill="none">
  <path d="M8 10l4 4 4-4" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path>
</svg>
`;

const EXPAND_ICON = `
<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none">
  <path d="M15 4h5v5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path>
  <path d="M14 10l6-6" stroke="currentColor" stroke-width="2" stroke-linecap="round"></path>
  <path d="M9 20H4v-5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path>
  <path d="M10 14l-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round"></path>
</svg>
`;

const DOWNLOAD_ICON = `
<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" aria-hidden="true" viewBox="0 0 24 24" fill="none">
  <path d="M12 4v10" stroke="currentColor" stroke-width="2" stroke-linecap="round"></path>
  <path d="M8 10l4 4 4-4" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path>
  <path d="M5 20h14" stroke="currentColor" stroke-width="2" stroke-linecap="round"></path>
</svg>
`;

const STATUS_META = {
  preparing: { label: 'Preparando ambiente', tone: 'busy' },
  reading: { label: 'Lendo arquivo', tone: 'busy' },
  executing: { label: 'Executando Python', tone: 'busy' },
  generating: { label: 'Gerando arquivo', tone: 'busy' },
  finalizing: { label: 'Finalizando', tone: 'busy' },
  completed: { label: 'Analise concluida', tone: 'done' },
  error: { label: 'Falhou', tone: 'error' },
};

const TEXT_EXTENSIONS = new Set([
  'txt', 'md', 'csv', 'log', 'json', 'xml', 'yml', 'yaml', 'toml', 'ini',
  'html', 'css', 'js', 'ts', 'py', 'java', 'c', 'cpp', 'sql',
]);

const IMAGE_EXTENSIONS = new Set(['png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'svg']);
const SPREADSHEET_EXTENSIONS = new Set(['xlsx', 'xls', 'csv']);
const DOCUMENT_EXTENSIONS = new Set(['pdf', 'doc', 'docx', 'md', 'txt']);
const PRESENTATION_EXTENSIONS = new Set(['ppt', 'pptx']);

function cleanText(value) {
  return String(value || '').trim();
}

function extFromFilename(filename = '') {
  const value = cleanText(filename);
  if (!value.includes('.')) return '';
  return cleanText(value.split('.').pop()).toLowerCase();
}

function extLabel(filename) {
  const ext = extFromFilename(filename);
  return (ext || 'arq').slice(0, 4).toUpperCase();
}

function classifyArtifact(filename = '') {
  const ext = extFromFilename(filename);
  if (IMAGE_EXTENSIONS.has(ext)) return 'image';
  if (SPREADSHEET_EXTENSIONS.has(ext)) return 'spreadsheet';
  if (PRESENTATION_EXTENSIONS.has(ext)) return 'presentation';
  if (ext === 'pdf') return 'pdf';
  if (TEXT_EXTENSIONS.has(ext)) return 'text';
  if (DOCUMENT_EXTENSIONS.has(ext)) return 'document';
  return 'file';
}

function resolveRunKey(payload = {}) {
  const itemId = cleanText(payload?.item_id);
  if (itemId) return itemId;

  const outputIndex = payload?.output_index;
  if (outputIndex !== undefined && outputIndex !== null && outputIndex !== '') {
    return `output:${outputIndex}`;
  }

  return 'default';
}

function buildArtifactIdentityKey({
  containerId = '',
  filename = '',
  href = '',
  fileId = '',
} = {}) {
  const normalizedContainerId = cleanText(containerId).toLowerCase();
  const normalizedFilename = cleanText(filename).toLowerCase();
  const normalizedHref = cleanText(href).toLowerCase();
  const normalizedFileId = cleanText(fileId).toLowerCase();
  const hrefFilename = filenameFromSandboxHref(normalizedHref).toLowerCase();
  const effectiveFilename = normalizedFilename || hrefFilename;

  if (normalizedContainerId && effectiveFilename) {
    return `container:${normalizedContainerId}:filename:${effectiveFilename}`;
  }
  if (effectiveFilename) {
    return `filename:${effectiveFilename}`;
  }
  if (normalizedFileId) {
    return `file:${normalizedFileId}`;
  }
  if (normalizedHref) {
    return `href:${normalizedHref}`;
  }
  return '';
}

function scoreArtifactEntry(entry = {}) {
  let score = 0;
  if (entry._hasSandboxPath) score += 8;
  if (cleanText(entry.previewUrl)) score += 4;
  if (cleanText(entry.downloadUrl)) score += 2;
  if (cleanText(entry.containerId)) score += 2;
  if (cleanText(entry.filename)) score += 1;
  return score;
}

function mergeArtifactEntry(existing, incoming) {
  const preferred = scoreArtifactEntry(incoming) > scoreArtifactEntry(existing) ? incoming : existing;
  const fallback = preferred === incoming ? existing : incoming;

  return {
    ...fallback,
    ...preferred,
    key: cleanText(preferred.key || existing.key || incoming.key),
    identityKey: cleanText(preferred.identityKey || existing.identityKey || incoming.identityKey),
    filename: cleanText(preferred.filename || fallback.filename),
    downloadUrl: cleanText(preferred.downloadUrl || fallback.downloadUrl),
    previewUrl: cleanText(preferred.previewUrl || fallback.previewUrl),
    containerId: cleanText(preferred.containerId || fallback.containerId),
    kind: preferred.kind || fallback.kind,
    ext: cleanText(preferred.ext || fallback.ext),
    _identityKey: cleanText(preferred._identityKey || fallback._identityKey),
    _hasSandboxPath: Boolean(preferred._hasSandboxPath || fallback._hasSandboxPath),
  };
}

function buildArtifactEntries(payload = {}, fallbackContainerId = '') {
  const containerId = cleanText(resolveCodeInterpreterContainerId(payload) || fallbackContainerId);
  const entries = [];
  const generatedArtifacts = Array.isArray(payload?.generated_artifacts) ? payload.generated_artifacts : [];
  const sources = Array.isArray(payload?.sources) ? payload.sources : [];

  function pushEntry({
    sourceContainerId,
    filename,
    href = '',
    fileId = '',
    downloadUrl,
    previewUrl,
  }) {
    const identityKey = buildArtifactIdentityKey({
      containerId: sourceContainerId,
      filename,
      href,
      fileId,
    });
    if (!identityKey) return;

    entries.push({
      key: `${identityKey}::${href || fileId || filename || 'artifact'}`,
      identityKey,
      filename: filename || 'arquivo-gerado',
      downloadUrl,
      previewUrl,
      containerId: sourceContainerId,
      kind: classifyArtifact(filename),
      ext: extFromFilename(filename),
      _identityKey: identityKey,
      _hasSandboxPath: href.startsWith('sandbox:/'),
    });
  }

  if (generatedArtifacts.length) {
    for (const artifact of generatedArtifacts) {
      const href = cleanText(artifact?.url);
      const fileId = cleanText(artifact?.file_id);
      const sourceContainerId = cleanText(artifact?.container_id || containerId);
      const filename = cleanText(artifact?.filename || artifact?.label || filenameFromSandboxHref(href));
      const downloadUrl = buildContainerFileDownloadUrl({
        containerId: sourceContainerId,
        href,
        fileId,
        filename,
      });
      const previewUrl = buildContainerFileDownloadUrl({
        containerId: sourceContainerId,
        href,
        fileId,
        filename,
        disposition: 'inline',
      });
      if (!downloadUrl) continue;
      pushEntry({
        sourceContainerId,
        filename,
        href,
        fileId,
        downloadUrl,
        previewUrl,
      });
    }
  } else {
    for (const source of sources) {
      const origins = Array.isArray(source?.origins) ? source.origins.map((value) => cleanText(value).toLowerCase()) : [];
      const isGenerated = origins.includes('code_interpreter');
      const href = cleanText(source?.url);
      const fileId = cleanText(source?.file_id);
      if (!isGenerated && !href.startsWith('sandbox:/') && !fileId) continue;

      const sourceContainerId = cleanText(source?.container_id || containerId);
      const filename = cleanText(source?.filename || source?.label || filenameFromSandboxHref(href));
      const downloadUrl = buildContainerFileDownloadUrl({
        containerId: sourceContainerId,
        href,
        fileId,
        filename,
      });
      const previewUrl = buildContainerFileDownloadUrl({
        containerId: sourceContainerId,
        href,
        fileId,
        filename,
        disposition: 'inline',
      });
      if (!downloadUrl) continue;
      pushEntry({
        sourceContainerId,
        filename,
        href,
        fileId,
        downloadUrl,
        previewUrl,
      });
    }
  }

  const links = extractSandboxLinksFromText(payload?.output_text || '');
  for (const link of links) {
    const sourceContainerId = containerId;
    const filename = cleanText(link?.filename || link?.label);
    const downloadUrl = buildContainerFileDownloadUrl({
      containerId: sourceContainerId,
      href: link?.href,
      filename,
    });
    const previewUrl = buildContainerFileDownloadUrl({
      containerId: sourceContainerId,
      href: link?.href,
      filename,
      disposition: 'inline',
    });
    if (!downloadUrl) continue;
    pushEntry({
      sourceContainerId,
      filename,
      href: cleanText(link?.href),
      downloadUrl,
      previewUrl,
    });
  }

  const deduped = new Map();
  for (const entry of entries) {
    const existing = deduped.get(entry._identityKey);
    if (!existing) {
      deduped.set(entry._identityKey, entry);
      continue;
    }
    deduped.set(entry._identityKey, mergeArtifactEntry(existing, entry));
  }

  return [...deduped.values()].map(({ _identityKey, _hasSandboxPath, ...entry }) => entry);
}

function hasCodeInterpreterEvidence(payload = {}) {
  if (payload?.tool_usage?.code_interpreter_used) return true;
  if (Array.isArray(payload?.generated_artifacts) && payload.generated_artifacts.length) return true;

  const activity = Array.isArray(payload?.activity) ? payload.activity : [];
  if (activity.some((entry) => cleanText(entry?.type).toLowerCase() === 'code_interpreter')) {
    return true;
  }

  const sources = Array.isArray(payload?.sources) ? payload.sources : [];
  return sources.some((source) => {
    const origins = Array.isArray(source?.origins)
      ? source.origins.map((value) => cleanText(value).toLowerCase())
      : [];
    if (origins.includes('code_interpreter')) return true;

    const url = cleanText(source?.url);
    const containerId = cleanText(source?.container_id);
    return Boolean(containerId && url.startsWith('sandbox:/'));
  });
}

function createPreviewStage(kind, filename) {
  const stage = createElement('div', { className: `ci-generated-file__preview is-${kind}` });

  if (kind === 'spreadsheet') {
    const grid = createElement('div', { className: 'ci-generated-file__sheet' });
    const cols = createElement('div', { className: 'ci-generated-file__sheet-cols' });
    ['A', 'B', 'C', 'D'].forEach((label) => {
      cols.appendChild(createElement('span', { innerText: label }));
    });
    const rows = createElement('div', { className: 'ci-generated-file__sheet-rows' });
    for (let index = 0; index < 4; index += 1) {
      const row = createElement('div', { className: 'ci-generated-file__sheet-row' });
      for (let cellIndex = 0; cellIndex < 4; cellIndex += 1) {
        row.appendChild(createElement('span'));
      }
      rows.appendChild(row);
    }
    grid.append(cols, rows);
    stage.appendChild(grid);
    return stage;
  }

  if (kind === 'presentation') {
    const slide = createElement('div', { className: 'ci-generated-file__slide' });
    slide.append(
      createElement('span', { className: 'ci-generated-file__slide-title' }),
      createElement('span', { className: 'ci-generated-file__slide-line' }),
      createElement('span', { className: 'ci-generated-file__slide-line short' }),
    );
    stage.appendChild(slide);
    return stage;
  }

  const page = createElement('div', { className: 'ci-generated-file__page' });
  page.appendChild(createElement('span', {
    className: 'ci-generated-file__page-ext',
    innerText: extLabel(filename),
  }));
  for (let index = 0; index < 4; index += 1) {
    page.appendChild(createElement('span', {
      className: `ci-generated-file__page-line${index === 2 ? ' short' : ''}`,
    }));
  }
  stage.appendChild(page);
  return stage;
}

function createFallbackPreviewNode(artifact) {
  const wrap = createElement('div', { className: 'ci-generated-preview-fallback' });
  const icon = createElement('div', { className: 'ci-generated-preview-fallback__icon' });
  icon.innerHTML = createDocBadgeSvg(extLabel(artifact.filename), 48);
  const title = createElement('div', {
    className: 'ci-generated-preview-fallback__title',
    innerText: artifact.filename,
  });
  const text = createElement('p', {
    className: 'ci-generated-preview-fallback__text',
    innerText: 'Visualizacao interna limitada para este tipo de arquivo. Use baixar ou abrir em uma ferramenta externa.',
  });
  const actions = createElement('div', { className: 'ci-generated-preview-fallback__actions' });
  const download = createElement('a', {
    className: 'ci-generated-preview-fallback__download',
    href: artifact.downloadUrl,
    target: '_blank',
    rel: 'noreferrer noopener',
    download: artifact.filename,
    innerText: 'Baixar arquivo',
  });
  bindGeneratedFileDownload(download, {
    downloadUrl: artifact.downloadUrl,
    downloadName: artifact.filename,
  });
  actions.appendChild(download);
  wrap.append(icon, title, text, actions);
  return wrap;
}

function createTextPreviewNode(artifact) {
  const block = createCodeBlock({ code: 'Carregando...', lang: 'txt' });
  block.setStreaming?.(true);

  fetch(artifact.previewUrl)
    .then((response) => response.text())
    .then((text) => {
      block.setCodeText?.(text || '');
      block.setStreaming?.(false);
    })
    .catch(() => {
      block.setCodeText?.('Nao foi possivel carregar o conteudo deste arquivo.');
      block.setStreaming?.(false);
    });

  return block;
}

function createImagePreviewNode(artifact) {
  const wrap = createElement('div', { className: 'ci-generated-preview-image' });
  const img = createElement('img', {
    className: 'ci-generated-preview-image__img',
    src: artifact.previewUrl || artifact.downloadUrl,
    alt: artifact.filename,
  });
  wrap.appendChild(img);
  return wrap;
}

function createArtifactPanelNode(artifact) {
  if (artifact.kind === 'pdf') {
    return createDocViewer({
      src: artifact.previewUrl || artifact.downloadUrl,
      mime: 'application/pdf',
      name: artifact.filename,
    });
  }

  if (artifact.kind === 'text' || artifact.ext === 'csv') {
    return createTextPreviewNode(artifact);
  }

  if (artifact.kind === 'image') {
    return createImagePreviewNode(artifact);
  }

  return createFallbackPreviewNode(artifact);
}

export function createCodeInterpreterAnalysisCard() {
  const host = getSidePanelHost();

  const root = createElement('section', {
    className: 'ci-analysis-card',
    hidden: true,
  });

  const headerButton = createElement('button', {
    className: 'ci-analysis-card__toggle',
    type: 'button',
    'aria-expanded': 'false',
  });

  const headerMain = createElement('div', { className: 'ci-analysis-card__toggle-main' });
  const eyebrow = createElement('span', {
    className: 'ci-analysis-card__eyebrow is-busy',
    innerText: STATUS_META.preparing.label,
  });
  headerMain.append(eyebrow);

  const headerMeta = createElement('div', { className: 'ci-analysis-card__toggle-meta' });
  const chevron = createElement('span', { className: 'ci-analysis-card__chevron' });
  chevron.innerHTML = CHEVRON_ICON.trim();
  headerMeta.append(chevron);
  headerButton.append(headerMain, headerMeta);

  const artifactsWrap = createElement('div', {
    className: 'ci-analysis-card__artifacts',
    hidden: true,
  });

  const body = createElement('div', {
    className: 'ci-analysis-card__body',
    hidden: true,
  });
  const emptyState = createElement('div', {
    className: 'ci-analysis-card__empty',
    innerText: 'O codigo Python usado na execucao vai aparecer aqui.',
  });
  const runsWrap = createElement('div', { className: 'ci-analysis-card__runs' });
  body.append(emptyState, runsWrap);

  root.append(headerButton, artifactsWrap, body);

  const state = {
    visible: false,
    primed: false,
    used: false,
    open: false,
    status: 'preparing',
    runs: new Map(),
    artifacts: new Map(),
    artifactPanels: new Map(),
    containerId: '',
  };

  function ensureVisible() {
    if (state.visible) return;
    state.visible = true;
    root.hidden = false;
  }

  function hideIfUnused() {
    if (state.used || state.runs.size || state.artifacts.size) return;
    state.visible = false;
    state.primed = false;
    root.hidden = true;
  }

  function setOpen(nextOpen) {
    state.open = Boolean(nextOpen);
    headerButton.setAttribute('aria-expanded', state.open ? 'true' : 'false');
    root.classList.toggle('is-open', state.open);
    body.hidden = !state.open;
  }

  function setStatus(nextStatus, overrideLabel = '') {
    const meta = STATUS_META[nextStatus] || STATUS_META.preparing;
    state.status = nextStatus in STATUS_META ? nextStatus : 'preparing';
    const label = cleanText(overrideLabel) || meta.label;
    eyebrow.textContent = label;
    eyebrow.className = `ci-analysis-card__eyebrow is-${meta.tone}`;
  }

  function createRunSection() {
    const section = createElement('section', { className: 'ci-analysis-run' });
    const placeholder = createElement('div', {
      className: 'ci-analysis-run__placeholder',
      innerText: 'Aguardando o codigo Python.',
    });

    section.appendChild(placeholder);
    runsWrap.appendChild(section);
    emptyState.hidden = true;

    return {
      section,
      placeholder,
      codeBlock: null,
    };
  }

  function ensureRun(payload = {}) {
    const key = resolveRunKey(payload);
    if (!state.runs.has(key)) {
      state.runs.set(key, createRunSection());
    }
    return state.runs.get(key);
  }

  function ensureRunCodeBlock(run) {
    if (run.codeBlock) return run.codeBlock;

    const block = createCodeBlock({
      code: '',
      lang: 'python',
      classes: ['ci-analysis-run__codeblock', 'is-streaming'],
    });
    block.setStreaming?.(true);
    run.placeholder.remove();
    run.codeBlock = block;
    run.section.appendChild(block);
    return block;
  }

  function openArtifactPanel(artifact) {
    const panelId = `ci-generated:${artifact.identityKey || artifact.key}`;
    let handle = state.artifactPanels.get(panelId);
    if (!handle) {
      handle = host.registerItem({
        kind: 'panel',
        id: panelId,
        title: artifact.filename,
        icon: createDocBadgeSvg(extLabel(artifact.filename), 16),
        priority: 12,
      });
      state.artifactPanels.set(panelId, handle);
    }

    handle.open(() => createArtifactPanelNode(artifact), {
      title: artifact.filename,
    });
  }

  function refreshArtifactsView() {
    artifactsWrap.innerHTML = '';
    artifactsWrap.hidden = state.artifacts.size === 0;

    for (const artifact of state.artifacts.values()) {
      const card = createElement('article', {
        className: `ci-generated-file ci-generated-file--${artifact.kind}`,
      });

      const header = createElement('div', { className: 'ci-generated-file__header' });
      const titleWrap = createElement('div', { className: 'ci-generated-file__title-wrap' });
      const icon = createElement('span', { className: 'ci-generated-file__icon' });
      icon.innerHTML = createDocBadgeSvg(extLabel(artifact.filename), 34);
      const titleGroup = createElement('div', { className: 'ci-generated-file__title-group' });
      const name = createElement('div', {
        className: 'ci-generated-file__name',
        innerText: artifact.filename,
      });
      const meta = createElement('div', {
        className: 'ci-generated-file__meta',
        innerText: 'Arquivo gerado',
      });
      titleGroup.append(name, meta);
      titleWrap.append(icon, titleGroup);

      const actions = createElement('div', { className: 'ci-generated-file__actions' });
      const download = createElement('a', {
        className: 'ci-generated-file__action',
        href: artifact.downloadUrl,
        target: '_blank',
        rel: 'noreferrer noopener',
        download: artifact.filename,
        title: 'Baixar arquivo',
        'aria-label': `Baixar ${artifact.filename}`,
      });
      download.innerHTML = DOWNLOAD_ICON.trim();
      bindGeneratedFileDownload(download, {
        downloadUrl: artifact.downloadUrl,
        downloadName: artifact.filename,
      });

      const expand = createElement('button', {
        className: 'ci-generated-file__action',
        type: 'button',
        title: 'Expandir visualizacao',
        'aria-label': `Expandir visualizacao de ${artifact.filename}`,
      });
      expand.innerHTML = EXPAND_ICON.trim();
      expand.addEventListener('click', () => openArtifactPanel(artifact));

      actions.append(download, expand);
      header.append(titleWrap, actions);

      const previewWrap = createElement('button', {
        className: 'ci-generated-file__preview-wrap',
        type: 'button',
        title: `Abrir ${artifact.filename}`,
      });
      previewWrap.appendChild(createPreviewStage(artifact.kind, artifact.filename));
      previewWrap.addEventListener('click', () => openArtifactPanel(artifact));

      card.append(header, previewWrap);
      artifactsWrap.appendChild(card);
    }
  }

  function mergeArtifacts(payload = {}) {
    const nextContainerId = cleanText(resolveCodeInterpreterContainerId(payload) || payload?.container_id || state.containerId);
    if (nextContainerId) {
      state.containerId = nextContainerId;
    }

    const entries = buildArtifactEntries(payload, state.containerId);
    if (!entries.length) {
      return;
    }

    ensureVisible();
    state.used = true;
    for (const entry of entries) {
      const artifactIdentity = cleanText(entry.identityKey || entry.filename || entry.key);
      if (!artifactIdentity) continue;
      const existing = state.artifacts.get(artifactIdentity);
      state.artifacts.set(
        artifactIdentity,
        existing ? mergeArtifactEntry(existing, entry) : entry,
      );
    }
    refreshArtifactsView();
  }

  function stopAllStreamingBlocks() {
    for (const run of state.runs.values()) {
      run.codeBlock?.setStreaming?.(false);
    }
  }

  function markUsed() {
    state.used = true;
    ensureVisible();
  }

  function beginLiveAnalysis(status) {
    markUsed();
    setOpen(true);
    setStatus(status);
  }

  headerButton.addEventListener('click', () => {
    setOpen(!state.open);
  });

  return {
    element: root,
    primePending() {
      state.primed = true;
      setStatus('preparing');
    },
    onCIInProgress(payload = {}) {
      beginLiveAnalysis('preparing');
      ensureRun(payload);
    },
    onCIInterpreting(payload = {}) {
      beginLiveAnalysis('reading');
      ensureRun(payload);
    },
    onCICodeDelta(payload = {}) {
      beginLiveAnalysis('executing');
      const run = ensureRun(payload);
      ensureRunCodeBlock(run).appendCodeDelta?.(payload?.delta || '');
    },
    onCICodeDone(payload = {}) {
      beginLiveAnalysis('generating');
      const run = ensureRun(payload);
      run.codeBlock?.setStreaming?.(false);
    },
    onCICompleted(payload = {}) {
      beginLiveAnalysis('finalizing');
      const run = ensureRun(payload);
      run.codeBlock?.setStreaming?.(false);
      if (cleanText(payload?.container_id)) {
        state.containerId = cleanText(payload.container_id);
      }
    },
    mergeMetadata(payload = {}) {
      const toolUsage = payload?.tool_usage || {};
      if (toolUsage?.code_interpreter_used) {
        markUsed();
      }
      mergeArtifacts(payload);
    },
    finalize(payload = {}) {
      const used = Boolean(
        hasCodeInterpreterEvidence(payload)
        || state.used
        || state.runs.size
        || state.artifacts.size
      );
      if (!used) {
        hideIfUnused();
        return;
      }

      markUsed();
      mergeArtifacts(payload);
      stopAllStreamingBlocks();
      setStatus('completed');
      setOpen(state.artifacts.size === 0);
    },
    markError(message = '') {
      if (!state.visible && !state.primed) return;
      ensureVisible();
      stopAllStreamingBlocks();
      setOpen(true);
      setStatus('error', message);
    },
    dispose() {},
  };
}
