import {
  bindGeneratedFileDownload,
  buildContainerFileDownloadUrl,
  extractSandboxLinksFromText,
  isSandboxHref,
} from '../../ui/messages/generatedFileLinks.js';

function createSection(title) {
  const section = document.createElement('section');
  section.className = 'sources-panel-section';

  const heading = document.createElement('h3');
  heading.className = 'sources-panel-heading';
  heading.textContent = title;

  section.appendChild(heading);
  return section;
}

function createMetaText(parts = []) {
  return parts
    .map((part) => String(part || '').trim())
    .filter(Boolean)
    .join(' | ');
}

function formatSourceType(type) {
  const normalized = String(type || '').trim();
  if (!normalized) return '';
  if (normalized === 'url' || normalized === 'inline_link') return 'Web';
  if (normalized === 'file' || normalized === 'file_path') return 'Arquivo';
  if (normalized === 'function_call') return 'Funcao';
  return normalized.replace(/_/g, ' ');
}

function formatOrigins(origins = []) {
  if (!Array.isArray(origins)) return '';

  const labels = origins
    .map((origin) => {
      const normalized = String(origin || '').trim();
      if (!normalized) return '';
      if (normalized === 'web_search') return 'pesquisa web';
      if (normalized === 'file_search') return 'busca em arquivo';
      if (normalized === 'annotation') return 'citacao';
      if (normalized === 'inline') return 'link citado';
      if (normalized === 'code_interpreter') return 'code interpreter';
      return normalized.replace(/_/g, ' ');
    })
    .filter(Boolean);

  return labels.join(', ');
}

function getFaviconUrl(rawUrl) {
  try {
    const url = new URL(rawUrl, window.location.href);
    return `${url.origin}/favicon.ico`;
  } catch {
    return '';
  }
}

function createFavicon(rawUrl, fallbackText = '') {
  const wrap = document.createElement('span');
  wrap.className = 'source-card-icon-wrap';

  const fallback = document.createElement('span');
  fallback.className = 'source-card-icon-fallback';
  fallback.textContent = String(fallbackText || '?').slice(0, 1).toUpperCase();
  wrap.appendChild(fallback);

  const src = getFaviconUrl(rawUrl);
  if (!src) return wrap;

  const img = document.createElement('img');
  img.className = 'source-card-icon';
  img.src = src;
  img.alt = '';
  img.loading = 'lazy';
  img.decoding = 'async';
  img.referrerPolicy = 'no-referrer';
  img.addEventListener('load', () => {
    fallback.hidden = true;
  }, { once: true });
  img.addEventListener('error', () => {
    img.remove();
  }, { once: true });

  wrap.prepend(img);
  return wrap;
}

function createSourceCard(source = {}) {
  const snippetSandboxLink = extractSandboxLinksFromText(String(source.snippet || ''))[0] || null;
  const downloadHref = source.url && isSandboxHref(source.url)
    ? buildContainerFileDownloadUrl({
      containerId: source.container_id,
      href: source.sandbox_path || source.url,
      fileId: source.file_id,
      filename: source.filename || source.label,
    })
    : source.container_id && (source.file_id || snippetSandboxLink)
      ? buildContainerFileDownloadUrl({
        containerId: source.container_id,
        href: snippetSandboxLink?.href,
        fileId: source.file_id,
        filename: source.filename || source.label || snippetSandboxLink?.filename,
      })
    : '';
  const href = downloadHref || source.url || '';
  const node = document.createElement(href ? 'a' : 'article');
  node.className = 'source-card';

  if (href) {
    node.href = href;
    node.target = '_blank';
    node.rel = 'noreferrer noopener';
    if (downloadHref) {
      const downloadName = String(source.filename || source.label || 'download').trim();
      node.setAttribute('download', downloadName);
      bindGeneratedFileDownload(node, {
        downloadUrl: downloadHref,
        downloadName,
      });
    }
  }

  const top = document.createElement('div');
  top.className = 'source-card-top';

  const title = document.createElement('div');
  title.className = 'source-card-title';
  title.textContent = String(
    source.label || source.title || source.filename || source.url || 'Fonte',
  ).trim();

  if (source.url) {
    top.appendChild(createFavicon(source.url, title.textContent));
  }
  top.appendChild(title);

  const meta = document.createElement('div');
  meta.className = 'source-card-meta';

  const score = Number(source.score);
  meta.textContent = createMetaText([
    formatSourceType(source.type),
    source.filename,
    Number.isFinite(score) ? `score ${score.toFixed(2)}` : '',
    formatOrigins(source.origins),
  ]) || 'Fonte utilizada pela resposta';

  node.append(top, meta);

  const snippet = String(source.snippet || '').trim();
  if (snippet) {
    const body = document.createElement('p');
    body.className = 'source-card-snippet';
    body.textContent = snippet;
    node.appendChild(body);
  }

  return node;
}

function createGeneratedArtifactCard(artifact = {}) {
  const href = buildContainerFileDownloadUrl({
    containerId: artifact.container_id,
    href: artifact.sandbox_path || artifact.url,
    fileId: artifact.file_id,
    filename: artifact.filename || artifact.label,
  });
  const node = document.createElement(href ? 'a' : 'article');
  node.className = 'source-card';

  if (href) {
    node.href = href;
    node.target = '_blank';
    node.rel = 'noreferrer noopener';
    const downloadName = String(artifact.filename || artifact.label || 'download').trim();
    node.setAttribute('download', downloadName);
    bindGeneratedFileDownload(node, {
      downloadUrl: href,
      downloadName,
    });
  }

  const top = document.createElement('div');
  top.className = 'source-card-top';

  const title = document.createElement('div');
  title.className = 'source-card-title';
  title.textContent = String(artifact.label || artifact.filename || artifact.file_id || 'Arquivo gerado').trim();
  top.appendChild(title);

  const meta = document.createElement('div');
  meta.className = 'source-card-meta';
  meta.textContent = createMetaText([
    'Arquivo gerado',
    artifact.filename,
    formatOrigins(artifact.origins),
  ]) || 'Arquivo gerado pelo Code Interpreter';

  node.append(top, meta);

  const snippet = String(artifact.snippet || '').trim();
  if (snippet) {
    const body = document.createElement('p');
    body.className = 'source-card-snippet';
    body.textContent = snippet;
    node.appendChild(body);
  }

  return node;
}

function createActivityItem(entry = {}) {
  const node = document.createElement('article');
  node.className = 'activity-card';

  const top = document.createElement('div');
  top.className = 'activity-card-top';

  const title = document.createElement('div');
  title.className = 'activity-card-title';
  title.textContent = String(entry.title || entry.type || 'Atividade').trim();

  const status = document.createElement('span');
  status.className = 'activity-card-status';
  status.textContent = String(entry.status || 'completed').trim();

  top.append(title, status);
  node.appendChild(top);

  const details = Array.isArray(entry.details) ? entry.details.filter(Boolean) : [];
  if (details.length) {
    const meta = document.createElement('div');
    meta.className = 'activity-card-meta';
    meta.textContent = details.join(' | ');
    node.appendChild(meta);
  }

  const summary = String(entry.summary || '').trim();
  if (summary) {
    const body = document.createElement('p');
    body.className = 'activity-card-summary';
    body.textContent = summary;
    node.appendChild(body);
  }

  const queries = Array.isArray(entry.queries) ? entry.queries.filter(Boolean).slice(0, 4) : [];
  if (queries.length) {
    const list = document.createElement('ul');
    list.className = 'activity-card-list';
    for (const query of queries) {
      const item = document.createElement('li');
      item.textContent = String(query);
      list.appendChild(item);
    }
    node.appendChild(list);
  }

  return node;
}

export function createSourcesPanel({
  sources = [],
  generatedArtifacts = [],
  activity = [],
} = {}) {
  const root = document.createElement('div');
  root.className = 'sources-panel';

  if (Array.isArray(activity) && activity.length) {
    const section = createSection('Atividade');
    const list = document.createElement('div');
    list.className = 'activity-card-listing';
    for (const entry of activity) {
      list.appendChild(createActivityItem(entry));
    }
    section.appendChild(list);
    root.appendChild(section);
  }

  if (Array.isArray(generatedArtifacts) && generatedArtifacts.length) {
    const section = createSection(`Arquivos Gerados (${generatedArtifacts.length})`);
    const list = document.createElement('div');
    list.className = 'sources-card-list';
    for (const artifact of generatedArtifacts) {
      list.appendChild(createGeneratedArtifactCard(artifact));
    }
    section.appendChild(list);
    root.appendChild(section);
  }

  if (Array.isArray(sources) && sources.length) {
    const section = createSection(`Fontes (${sources.length})`);
    const list = document.createElement('div');
    list.className = 'sources-card-list';
    for (const source of sources) {
      list.appendChild(createSourceCard(source));
    }
    section.appendChild(list);
    root.appendChild(section);
  } else if ((!Array.isArray(generatedArtifacts) || !generatedArtifacts.length) && (!Array.isArray(activity) || !activity.length)) {
    const empty = document.createElement('p');
    empty.className = 'sources-panel-empty';
    empty.textContent = 'Nenhuma fonte explicita foi retornada para esta resposta.';
    root.appendChild(empty);
  }

  return root;
}
