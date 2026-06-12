function cleanText(value) {
  return String(value || '').trim();
}

const SANDBOX_MARKDOWN_LINK_RE = /\[([^\]]+)\]\((sandbox:\/mnt\/data\/[^)\s]+)\)/gi;

export function isSandboxHref(value) {
  const href = cleanText(value);
  return /^sandbox:\/mnt\/data\//i.test(href);
}

export function normalizeSandboxPath(value) {
  const href = cleanText(value);
  if (!href) return '';

  if (isSandboxHref(href)) {
    return href.replace(/^sandbox:/i, '');
  }

  return href.startsWith('/mnt/data/') ? href : '';
}

export function filenameFromSandboxHref(value) {
  const path = normalizeSandboxPath(value);
  if (!path) return '';

  const parts = path.split('/').filter(Boolean);
  return parts.length ? parts[parts.length - 1] : '';
}

export function extractSandboxLinksFromText(value) {
  const text = String(value || '');
  if (!text) return [];

  const links = [];
  const seen = new Set();
  let match = SANDBOX_MARKDOWN_LINK_RE.exec(text);
  while (match) {
    const label = cleanText(match[1]);
    const href = cleanText(match[2]);
    const key = `${label}::${href}`;
    if (!seen.has(key)) {
      seen.add(key);
      links.push({
        label,
        href,
        filename: filenameFromSandboxHref(href),
      });
    }
    match = SANDBOX_MARKDOWN_LINK_RE.exec(text);
  }

  SANDBOX_MARKDOWN_LINK_RE.lastIndex = 0;
  return links;
}

export function resolveCodeInterpreterContainerId(payload = {}) {
  const generatedArtifacts = Array.isArray(payload?.generated_artifacts) ? payload.generated_artifacts : [];
  for (let index = generatedArtifacts.length - 1; index >= 0; index -= 1) {
    const artifact = generatedArtifacts[index];
    const containerId = cleanText(artifact?.container_id);
    if (containerId) return containerId;
  }

  const outputItems = Array.isArray(payload?.output_items) ? payload.output_items : [];
  for (let index = outputItems.length - 1; index >= 0; index -= 1) {
    const item = outputItems[index];
    const itemType = cleanText(item?.type).toLowerCase();
    if (!itemType.includes('code_interpreter')) continue;

    const containerId = cleanText(item?.container_id);
    if (containerId) return containerId;
  }

  const sources = Array.isArray(payload?.sources) ? payload.sources : [];
  for (let index = sources.length - 1; index >= 0; index -= 1) {
    const source = sources[index];
    const origins = Array.isArray(source?.origins)
      ? source.origins.map((value) => cleanText(value).toLowerCase())
      : [];
    if (!origins.includes('code_interpreter')) continue;

    const containerId = cleanText(source?.container_id);
    if (containerId) return containerId;
  }

  const activity = Array.isArray(payload?.activity) ? payload.activity : [];
  for (let index = activity.length - 1; index >= 0; index -= 1) {
    const entry = activity[index];
    const details = Array.isArray(entry?.details) ? entry.details : [];
    const containerId = details
      .map((detail) => cleanText(detail))
      .find((detail) => /^cntr_/i.test(detail));
    if (containerId) return containerId;
  }

  return cleanText(payload?.container_id);
}

function hasFactualCodeInterpreterUsage(payload = {}) {
  if (payload?.tool_usage?.code_interpreter_used) return true;

  if (Array.isArray(payload?.generated_artifacts) && payload.generated_artifacts.length) {
    return true;
  }

  const outputItems = Array.isArray(payload?.output_items) ? payload.output_items : [];
  if (outputItems.some((item) => cleanText(item?.type).toLowerCase().includes('code_interpreter'))) {
    return true;
  }

  const activity = Array.isArray(payload?.activity) ? payload.activity : [];
  return activity.some((entry) => cleanText(entry?.type).toLowerCase() === 'code_interpreter');
}

export function buildContainerFileDownloadUrl({
  containerId,
  href,
  fileId,
  filename,
  disposition,
} = {}) {
  const normalizedContainerId = cleanText(containerId);
  const normalizedPath = normalizeSandboxPath(href);
  const normalizedFileId = cleanText(fileId);
  if (!normalizedContainerId || (!normalizedPath && !normalizedFileId)) return '';

  const params = new URLSearchParams({ container_id: normalizedContainerId });
  if (normalizedPath) params.set('path', normalizedPath);
  if (normalizedFileId) params.set('file_id', normalizedFileId);

  const downloadName = cleanText(filename) || filenameFromSandboxHref(normalizedPath);
  if (downloadName) {
    params.set('filename', downloadName);
  }
  const normalizedDisposition = cleanText(disposition).toLowerCase();
  if (normalizedDisposition === 'inline') {
    params.set('disposition', 'inline');
  }

  return `/api/ai/container-file-download?${params.toString()}`;
}

function triggerBrowserDownload(downloadUrl, downloadName) {
  if (!downloadUrl) return false;

  const link = document.createElement('a');
  link.href = downloadUrl;
  if (downloadName) {
    link.setAttribute('download', downloadName);
  }
  link.rel = 'noreferrer noopener';
  link.target = '_blank';
  link.style.display = 'none';
  document.body.appendChild(link);
  link.click();
  link.remove();
  return true;
}

export function bindGeneratedFileDownload(anchor, {
  downloadUrl,
  downloadName,
} = {}) {
  if (!(anchor instanceof HTMLAnchorElement)) return;
  const resolvedUrl = cleanText(downloadUrl);
  if (!resolvedUrl) return;

  anchor.dataset.generatedFileDownloadUrl = resolvedUrl;
  if (downloadName) {
    anchor.dataset.generatedFileDownloadName = downloadName;
  }

  if (anchor.dataset.generatedFileDownloadBound === 'true') return;

  anchor.addEventListener('click', (event) => {
    const currentUrl = cleanText(anchor.dataset.generatedFileDownloadUrl || anchor.getAttribute('href') || anchor.href);
    if (!currentUrl) return;
    event.preventDefault();
    event.stopPropagation();
    triggerBrowserDownload(
      currentUrl,
      cleanText(anchor.dataset.generatedFileDownloadName || anchor.getAttribute('download') || anchor.textContent),
    );
  });

  anchor.dataset.generatedFileDownloadBound = 'true';
}

function matchSandboxCandidate(anchor, candidates, used) {
  const currentLabel = cleanText(anchor?.textContent);
  if (!currentLabel) return null;

  let matched = candidates.find((candidate, index) => !used.has(index) && candidate.label === currentLabel);
  if (!matched) {
    matched = candidates.find((candidate, index) => !used.has(index) && candidate.filename === currentLabel);
  }
  if (!matched) {
    const firstUnusedIndex = candidates.findIndex((candidate, index) => !used.has(index));
    matched = firstUnusedIndex >= 0 ? candidates[firstUnusedIndex] : null;
  }

  if (!matched) return null;

  const matchedIndex = candidates.indexOf(matched);
  if (matchedIndex >= 0) used.add(matchedIndex);
  return matched;
}

function neutralizeSandboxLinksInContainer(container, payload = {}) {
  if (!(container instanceof HTMLElement)) return 0;

  const candidates = extractSandboxLinksFromText(payload?.output_text || '');
  const usedCandidates = new Set();
  let neutralized = 0;
  const anchors = [...container.querySelectorAll('a')];

  for (const anchor of anchors) {
    const rawHref = cleanText(anchor.dataset.originalSandboxHref || anchor.getAttribute('href') || anchor.href);
    const candidate = isSandboxHref(rawHref)
      ? { href: rawHref }
      : matchSandboxCandidate(anchor, candidates, usedCandidates);
    if (!candidate) continue;

    const replacement = document.createElement('span');
    replacement.textContent = anchor.textContent || '';
    replacement.className = 'generated-file-link--unresolved';
    anchor.replaceWith(replacement);
    neutralized += 1;
  }

  return neutralized;
}

export function rewriteSandboxLinksInContainer(container, payload = {}) {
  if (!(container instanceof HTMLElement)) return 0;

  if (!hasFactualCodeInterpreterUsage(payload)) {
    return neutralizeSandboxLinksInContainer(container, payload);
  }

  const containerId = resolveCodeInterpreterContainerId(payload);
  if (!containerId) return 0;

  const candidates = extractSandboxLinksFromText(payload?.output_text || '');
  const generatedArtifacts = Array.isArray(payload?.generated_artifacts) ? payload.generated_artifacts : [];
  const usedCandidates = new Set();
  let rewritten = 0;
  const anchors = [...container.querySelectorAll('a')];
  for (const anchor of anchors) {
    const rawHref = cleanText(anchor.dataset.originalSandboxHref || anchor.getAttribute('href') || anchor.href);
    const artifactCandidate = generatedArtifacts.find((artifact) => {
      const artifactUrl = cleanText(artifact?.url);
      const artifactFilename = cleanText(artifact?.filename || artifact?.label);
      return (artifactUrl && artifactUrl === rawHref)
        || (artifactFilename && artifactFilename === cleanText(anchor.textContent));
    });
    const candidate = artifactCandidate
      ? {
          href: cleanText(artifactCandidate.url),
          filename: cleanText(artifactCandidate.filename || artifactCandidate.label),
          container_id: cleanText(artifactCandidate.container_id),
          file_id: cleanText(artifactCandidate.file_id),
        }
      : isSandboxHref(rawHref)
      ? { href: rawHref, filename: filenameFromSandboxHref(rawHref) }
      : matchSandboxCandidate(anchor, candidates, usedCandidates);
    if (!candidate) continue;

    const effectiveHref = cleanText(candidate.href || rawHref);
    const effectiveContainerId = cleanText(candidate.container_id || containerId);
    const effectiveFileId = cleanText(candidate.file_id);
    if (!effectiveFileId && !isSandboxHref(effectiveHref)) continue;

    const downloadUrl = buildContainerFileDownloadUrl({
      containerId: effectiveContainerId,
      href: effectiveHref,
      fileId: effectiveFileId,
      filename: anchor.getAttribute('download') || candidate.filename || anchor.textContent,
    });
    if (!downloadUrl) continue;

    anchor.dataset.originalSandboxHref = effectiveHref;
    anchor.dataset.containerId = containerId;
    anchor.dataset.containerPath = normalizeSandboxPath(effectiveHref);
    anchor.href = downloadUrl;
    const resolvedDownloadName = candidate.filename || filenameFromSandboxHref(effectiveHref) || cleanText(anchor.textContent) || 'download';
    anchor.setAttribute('download', resolvedDownloadName);
    anchor.target = '_blank';
    anchor.rel = 'noreferrer noopener';
    bindGeneratedFileDownload(anchor, {
      downloadUrl,
      downloadName: resolvedDownloadName,
    });
    rewritten += 1;
  }

  return rewritten;
}
