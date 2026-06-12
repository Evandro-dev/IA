function unwrapInternalCitationCandidate(value) {
  return String(value || '')
    .trim()
    .replace(/^[\s([{"'<#]+/g, '')
    .replace(/[\s)\]}",'.;:>]+$/g, '');
}

function isInternalCitationValue(value) {
  const raw = unwrapInternalCitationCandidate(value);
  if (!raw) return false;

  const candidates = new Set([raw]);

  try {
    const parsed = new URL(raw, window.location.href);
    candidates.add(unwrapInternalCitationCandidate(parsed.pathname.replace(/^\/+/, '').replace(/\/+$/, '')));
    candidates.add(unwrapInternalCitationCandidate(parsed.hash.replace(/^#/, '')));
  } catch {}

  for (const candidate of candidates) {
    if (candidate && /^turn\d+[a-z]+\d+$/i.test(candidate)) {
      return true;
    }
  }

  return false;
}

function isInternalCitationSource(source = {}) {
  const url = String(source?.url || source?.normalizedUrl || '').trim();
  if (url) {
    try {
      const parsed = new URL(url, window.location.href);
      if (/^https?:$/i.test(parsed.protocol) && !isInternalCitationValue(parsed.pathname) && !isInternalCitationValue(parsed.hash)) {
        return false;
      }
    } catch {}
  }

  return [
    source?.url,
    source?.normalizedUrl,
    source?.label,
    source?.title,
    source?.id,
  ].some((value) => isInternalCitationValue(value));
}

export function mergeSources(existingSources = [], newSources = []) {
  const bucket = new Map();

  const getKey = (source) => String(
    source?.id
    || source?.normalizedUrl
    || source?.url
    || source?.file_id
    || source?.filename
    || source?.label
    || ''
  ).trim();

  const mergeEntry = (current, incoming) => {
    const next = { ...(current || {}) };

    for (const [key, value] of Object.entries(incoming || {})) {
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

      if (!next[key] || key === 'snippet' || key === 'title') {
        next[key] = value;
      }
    }

    return next;
  };

  for (const source of existingSources) {
    if (!source || typeof source !== 'object') continue;
    if (isInternalCitationSource(source)) continue;
    const key = getKey(source);
    if (!key) continue;
    bucket.set(key, mergeEntry(bucket.get(key), source));
  }

  for (const source of newSources) {
    if (!source || typeof source !== 'object') continue;
    if (isInternalCitationSource(source)) continue;
    const key = getKey(source);
    if (!key) continue;
    bucket.set(key, mergeEntry(bucket.get(key), source));
  }

  return [...bucket.values()];
}

export function mergeGeneratedArtifacts(existingArtifacts = [], newArtifacts = []) {
  const bucket = new Map();

  const getKey = (artifact) => {
    const containerId = String(artifact?.container_id || '').trim().toLowerCase();
    const filename = String(artifact?.filename || artifact?.label || '').trim().toLowerCase();
    const sandboxPath = String(artifact?.sandbox_path || artifact?.url || '').trim().toLowerCase();
    const fileId = String(artifact?.file_id || '').trim().toLowerCase();

    if (containerId && filename) return `container:${containerId}:filename:${filename}`;
    if (containerId && sandboxPath) return `container:${containerId}:path:${sandboxPath}`;
    if (fileId) return `file:${fileId}`;
    if (filename) return `filename:${filename}`;
    return String(artifact?.id || '').trim();
  };

  const mergeEntry = (current, incoming) => {
    const next = { ...(current || {}) };

    for (const [key, value] of Object.entries(incoming || {})) {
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
  };

  for (const artifact of existingArtifacts) {
    if (!artifact || typeof artifact !== 'object') continue;
    const key = getKey(artifact);
    if (!key) continue;
    bucket.set(key, mergeEntry(bucket.get(key), artifact));
  }

  for (const artifact of newArtifacts) {
    if (!artifact || typeof artifact !== 'object') continue;
    const key = getKey(artifact);
    if (!key) continue;
    bucket.set(key, mergeEntry(bucket.get(key), artifact));
  }

  return [...bucket.values()];
}
