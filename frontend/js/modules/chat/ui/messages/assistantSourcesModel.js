function uid(prefix = 'sources') {
  return `${prefix}_${Math.random().toString(36).slice(2, 8)}${Date.now().toString(36).slice(-4)}`;
}

export function cleanText(value) {
  return String(value || '').trim();
}

function unwrapInternalCandidate(value) {
  return cleanText(value)
    .replace(/^[\s([{"'<#]+/g, '')
    .replace(/[\s)\]}",'.;:>]+$/g, '');
}

export function normalizeUrl(value) {
  const raw = cleanText(value);
  if (!raw) return '';

  try {
    const url = new URL(raw, window.location.href);
    url.hash = '';
    if (url.pathname.length > 1 && url.pathname.endsWith('/')) {
      url.pathname = url.pathname.slice(0, -1);
    }
    return url.toString();
  } catch {
    return raw;
  }
}

export function looksLikeUrlLabel(value) {
  const text = cleanText(value);
  if (!text) return false;
  return /^https?:\/\//i.test(text) || /^[\w.-]+\.[a-z]{2,}$/i.test(text);
}

export function getHostLabel(rawUrl) {
  try {
    const url = new URL(rawUrl, window.location.href);
    return url.hostname.replace(/^www\./i, '');
  } catch {
    return cleanText(rawUrl);
  }
}

function summarizeReasoning(reasoning) {
  if (!reasoning) return '';

  const summary = reasoning?.summary;
  if (typeof summary === 'string') return cleanText(summary);

  if (Array.isArray(summary)) {
    return summary
      .map((item) => {
        if (item && typeof item === 'object') {
          return cleanText(item.text || item.summary);
        }
        return cleanText(item);
      })
      .filter(Boolean)
      .join(' ');
  }

  return '';
}

export function normalizeSource(source = {}) {
  const type = cleanText(source.type) || 'source';
  const url = cleanText(source.url);
  const title = cleanText(source.title);
  const filename = cleanText(source.filename);
  const label =
    cleanText(source.label)
    || title
    || filename
    || url
    || type.replace(/_/g, ' ');

  return {
    ...source,
    id: cleanText(source.id) || `${type}:${url || filename || label}`,
    type,
    url,
    normalizedUrl: normalizeUrl(url),
    filename,
    label,
    title,
    snippet: cleanText(source.snippet),
    origins: Array.isArray(source.origins) ? source.origins.filter(Boolean) : [],
  };
}

export function normalizeGeneratedArtifact(artifact = {}) {
  const filename = cleanText(artifact.filename || artifact.label);
  const url = cleanText(artifact.url);
  const containerId = cleanText(artifact.container_id);
  const fileId = cleanText(artifact.file_id);
  const sandboxPath = cleanText(artifact.sandbox_path);
  const label = filename || cleanText(artifact.label) || cleanText(artifact.file_id) || 'Arquivo gerado';

  return {
    ...artifact,
    id: cleanText(artifact.id) || `${containerId}:${filename || fileId || sandboxPath || label}`,
    type: cleanText(artifact.type) || 'generated_file',
    label,
    filename,
    file_id: fileId,
    url,
    sandbox_path: sandboxPath,
    container_id: containerId,
    snippet: cleanText(artifact.snippet) || 'Arquivo gerado pelo Code Interpreter.',
    origins: Array.isArray(artifact.origins) ? artifact.origins.filter(Boolean) : ['code_interpreter'],
  };
}

function sourceOrigins(source = {}) {
  return Array.isArray(source.origins)
    ? source.origins.map((origin) => cleanText(origin).toLowerCase()).filter(Boolean)
    : [];
}

function generatedContainerSourceKey(source = {}) {
  const containerId = cleanText(source.container_id).toLowerCase();
  const filename = cleanText(source.filename || source.label).toLowerCase();
  if (!containerId || !filename) return '';
  return `container:${containerId}:filename:${filename}`;
}

function looksLikeGeneratedContainerSource(source = {}) {
  const origins = sourceOrigins(source);
  if (origins.includes('code_interpreter')) return true;

  const url = cleanText(source.url).toLowerCase();
  const sandboxPath = cleanText(source.sandbox_path).toLowerCase();
  return url.startsWith('sandbox:/') || sandboxPath.startsWith('/mnt/data/');
}

function mergeNormalizedSource(current = {}, incoming = {}) {
  const next = { ...current };

  for (const [key, value] of Object.entries(incoming)) {
    if (value == null || value === '') continue;

    if (key === 'origins' && Array.isArray(value)) {
      next.origins = [...new Set([...(next.origins || []), ...value.filter(Boolean)])];
      continue;
    }

    if (key === 'queries' && Array.isArray(value)) {
      next.queries = [...new Set([...(next.queries || []), ...value.filter(Boolean)])];
      continue;
    }

    if (Array.isArray(value)) {
      if (!Array.isArray(next[key]) || !next[key].length) {
        next[key] = value;
      }
      continue;
    }

    if (!next[key] || key === 'snippet' || key === 'title' || key === 'url') {
      next[key] = value;
    }
  }

  return next;
}

function mergeNormalizedArtifact(current = {}, incoming = {}) {
  const next = { ...current };

  for (const [key, value] of Object.entries(incoming)) {
    if (value == null || value === '') continue;

    if (key === 'origins' && Array.isArray(value)) {
      next.origins = [...new Set([...(next.origins || []), ...value.filter(Boolean)])];
      continue;
    }

    if (Array.isArray(value)) {
      if (!Array.isArray(next[key]) || !next[key].length) {
        next[key] = value;
      }
      continue;
    }

    if (!next[key] || key === 'snippet' || key === 'url' || key === 'sandbox_path' || key === 'file_id') {
      next[key] = value;
    }
  }

  return next;
}

function normalizeAnnotationCitation(annotation = {}) {
  const type = cleanText(annotation.type);
  if (!type) return null;

  if (type === 'url_citation') {
    const url = cleanText(annotation.url);
    if (!url) return null;

    return normalizeSource({
      id: `annotation:${type}:${annotation.annotation_index ?? annotation.start_index ?? url}`,
      type: 'url',
      url,
      title: cleanText(annotation.title),
      label: cleanText(annotation.title) || getHostLabel(url),
      snippet: cleanText(annotation.context_snippet),
      origins: ['annotation'],
    });
  }

  if (type === 'container_file_citation' || type === 'file_path') {
    const filename = cleanText(annotation.filename);
    const fileId = cleanText(annotation.file_id);
    const fallbackId = annotation.annotation_index ?? annotation.start_index ?? fileId ?? filename;

    return normalizeSource({
      id: `annotation:${type}:${fallbackId}`,
      type: type === 'file_path' ? 'file_path' : 'file',
      filename,
      file_id: fileId,
      label: filename || fileId || 'Arquivo citado',
      snippet: cleanText(annotation.context_snippet),
      origins: ['annotation'],
    });
  }

  return null;
}

export function getAnnotationCitations(payload = {}) {
  if (!Array.isArray(payload?.annotations)) return [];

  return payload.annotations
    .map((annotation) => normalizeAnnotationCitation(annotation))
    .filter(Boolean);
}

export function isInternalCitationHref(value) {
  const raw = unwrapInternalCandidate(value);
  if (!raw) return false;

  const candidates = new Set([raw]);

  try {
    const parsed = new URL(raw, window.location.href);
    candidates.add(unwrapInternalCandidate(parsed.pathname.replace(/^\/+/, '').replace(/\/+$/, '')));
    candidates.add(unwrapInternalCandidate(parsed.hash.replace(/^#/, '')));
  } catch {}

  for (const candidate of candidates) {
    if (candidate && /^turn\d+[a-z]+\d+$/i.test(candidate)) {
      return true;
    }
  }

  return false;
}

export function isInternalSource(source = {}) {
  const url = cleanText(source.url || source.normalizedUrl);
  if (url) {
    try {
      const parsed = new URL(url, window.location.href);
      if (/^https?:$/i.test(parsed.protocol) && !isInternalCitationHref(parsed.pathname) && !isInternalCitationHref(parsed.hash)) {
        return false;
      }
    } catch {}
  }

  return [
    source.url,
    source.normalizedUrl,
    source.label,
    source.title,
    source.id,
  ].some((value) => isInternalCitationHref(value));
}

export function normalizeActivity(activity = [], reasoning = null) {
  const list = Array.isArray(activity)
    ? activity.map((entry) => ({
      ...entry,
      id: cleanText(entry?.id) || uid('activity'),
      type: cleanText(entry?.type) || 'activity',
      title: cleanText(entry?.title) || cleanText(entry?.type) || 'Atividade',
      status: cleanText(entry?.status) || 'completed',
      details: Array.isArray(entry?.details) ? entry.details.filter(Boolean) : [],
      queries: Array.isArray(entry?.queries) ? entry.queries.filter(Boolean) : [],
      summary: cleanText(entry?.summary),
    }))
    : [];

  const reasoningSummary = summarizeReasoning(reasoning);
  if (reasoningSummary && !list.some((entry) => entry.type === 'reasoning')) {
    list.unshift({
      id: 'reasoning',
      type: 'reasoning',
      title: 'Pensando',
      status: 'completed',
      details: [],
      queries: [],
      summary: reasoningSummary,
    });
  }

  return list;
}

export function isInlineOnlySource(source = {}) {
  const origins = Array.isArray(source.origins) ? source.origins.filter(Boolean) : [];
  return origins.length > 0 && origins.every((origin) => origin === 'inline');
}

export function sourceIdentity(source = {}) {
  return cleanText(source.id)
    || normalizeUrl(source.url)
    || cleanText(source.file_id)
    || cleanText(source.filename)
    || cleanText(source.label);
}

export function dedupeSources(sources = []) {
  const generatedKeys = new Set(
    sources
      .map((source) => normalizeSource(source))
      .filter((source) => looksLikeGeneratedContainerSource(source))
      .map((source) => generatedContainerSourceKey(source))
      .filter(Boolean),
  );

  const bucket = new Map();
  const order = [];

  for (const source of sources) {
    const normalized = normalizeSource(source);
    const generatedKey = generatedContainerSourceKey(normalized);
    const key = generatedKey && (generatedKeys.has(generatedKey) || looksLikeGeneratedContainerSource(normalized))
      ? generatedKey
      : sourceIdentity(normalized);
    if (!key) continue;

    if (!bucket.has(key)) {
      bucket.set(key, normalized);
      order.push(key);
      continue;
    }

    bucket.set(key, mergeNormalizedSource(bucket.get(key), normalized));
  }

  return order.map((key) => bucket.get(key)).filter(Boolean);
}

export function generatedArtifactIdentity(artifact = {}) {
  const containerId = cleanText(artifact.container_id).toLowerCase();
  const filename = cleanText(artifact.filename || artifact.label).toLowerCase();
  const sandboxPath = cleanText(artifact.sandbox_path || artifact.url).toLowerCase();
  const fileId = cleanText(artifact.file_id).toLowerCase();

  if (containerId && filename) {
    return `container:${containerId}:filename:${filename}`;
  }
  if (containerId && sandboxPath) {
    return `container:${containerId}:path:${sandboxPath}`;
  }
  if (fileId) {
    return `file:${fileId}`;
  }
  if (filename) {
    return `filename:${filename}`;
  }
  return cleanText(artifact.id);
}

export function dedupeGeneratedArtifacts(artifacts = []) {
  const bucket = new Map();
  const order = [];

  for (const artifact of artifacts) {
    const normalized = normalizeGeneratedArtifact(artifact);
    const key = generatedArtifactIdentity(normalized);
    if (!key) continue;

    if (!bucket.has(key)) {
      bucket.set(key, normalized);
      order.push(key);
      continue;
    }

    bucket.set(key, mergeNormalizedArtifact(bucket.get(key), normalized));
  }

  return order.map((key) => bucket.get(key)).filter(Boolean);
}

export function sourceMatchesGeneratedArtifact(source = {}, artifact = {}) {
  const sourceContainerId = cleanText(source.container_id).toLowerCase();
  const sourceFilename = cleanText(source.filename || source.label).toLowerCase();
  const sourceFileId = cleanText(source.file_id).toLowerCase();
  const sourceUrl = cleanText(source.sandbox_path || source.url).toLowerCase();

  const artifactContainerId = cleanText(artifact.container_id).toLowerCase();
  const artifactFilename = cleanText(artifact.filename || artifact.label).toLowerCase();
  const artifactFileId = cleanText(artifact.file_id).toLowerCase();
  const artifactUrl = cleanText(artifact.sandbox_path || artifact.url).toLowerCase();

  if (sourceContainerId && artifactContainerId && sourceFilename && artifactFilename) {
    return sourceContainerId === artifactContainerId && sourceFilename === artifactFilename;
  }

  if (sourceFileId && artifactFileId) {
    return sourceFileId === artifactFileId;
  }

  if (sourceContainerId && artifactContainerId && sourceUrl && artifactUrl) {
    return sourceContainerId === artifactContainerId && sourceUrl === artifactUrl;
  }

  if (sourceFilename && artifactFilename) {
    return sourceFilename === artifactFilename;
  }

  return false;
}
