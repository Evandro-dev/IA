import { getSidePanelHost } from '../../components/SidePanel/SidePanelHost.js';
import { createSourcesPanel } from '../../components/SourcesPanel/SourcesPanel.js';
import {
  createPanelIcon,
  ensureMetaHost,
  ensureSourcesButton,
  setSourcesButtonContent,
} from './assistantSourcesButton.js';
import {
  cleanText,
  dedupeSources,
  dedupeGeneratedArtifacts,
  getAnnotationCitations,
  isInlineOnlySource,
  isInternalSource,
  normalizeGeneratedArtifact,
  normalizeActivity,
  normalizeSource,
  sourceMatchesGeneratedArtifact,
} from './assistantSourcesModel.js';
import {
  collectInlineSourcesInContainer,
  decorateInlineSources,
  decorateInlineSourcesInAssistantContainer,
  preserveInlineCitationNodes,
  refreshInlineSourcesInContainer,
} from './assistantInlineSources.js';
import { rewriteSandboxLinksInContainer } from './generatedFileLinks.js';

function uid(prefix = 'sources') {
  return `${prefix}_${Math.random().toString(36).slice(2, 8)}${Date.now().toString(36).slice(-4)}`;
}

function normalizeSourcesFromPayload(payload = {}) {
  if (!Array.isArray(payload.sources)) return [];

  const normalized = payload.sources
    .map(normalizeSource)
    .filter((source) => source?.label && !isInternalSource(source));

  return dedupeSources(normalized);
}

function normalizeGeneratedArtifactsFromPayload(payload = {}) {
  if (!Array.isArray(payload.generated_artifacts)) return [];

  return dedupeGeneratedArtifacts(
    payload.generated_artifacts
      .map(normalizeGeneratedArtifact)
      .filter((artifact) => artifact?.label),
  );
}

function buildAssistantPanelData(payload = {}) {
  const sources = normalizeSourcesFromPayload(payload);
  const generatedArtifacts = normalizeGeneratedArtifactsFromPayload(payload);
  const nonGeneratedSources = sources.filter((source) => (
    !generatedArtifacts.some((artifact) => sourceMatchesGeneratedArtifact(source, artifact))
  ));
  const richSources = nonGeneratedSources.filter((source) => !isInlineOnlySource(source));
  const panelSources = richSources.length ? richSources : nonGeneratedSources;
  const annotationCitations = getAnnotationCitations(payload);
  const activity = normalizeActivity(payload.activity, payload.reasoning);
  const responseId = cleanText(payload.response_id) || uid('resp');
  const model = cleanText(payload.model);

  return {
    responseId,
    model,
    sources: nonGeneratedSources,
    panelSources,
    generatedArtifacts,
    annotationCitations,
    activity,
  };
}

export function applyAssistantSources(row, payload = {}, options = {}) {
  const content = row?.__assistantContent || row?.querySelector?.('.message-content');
  rewriteSandboxLinksInContainer(content, payload);

  const decorateInline = options.decorateInline !== false;
  const metaHost = ensureMetaHost(row);
  if (!metaHost) return;

  const panelData = buildAssistantPanelData(payload);

  if (!panelData.panelSources.length && !panelData.generatedArtifacts.length && !panelData.activity.length) {
    metaHost.innerHTML = '';
    metaHost.hidden = true;
    if (row?.__assistantSourcesButton instanceof HTMLElement) {
      row.__assistantSourcesButton.hidden = true;
    }
    return;
  }

  const sidePanel = getSidePanelHost();
  const itemHandle = sidePanel.registerItem({
    kind: 'panel',
    id: `assistant-sources:${panelData.responseId}`,
    title: 'Fontes',
    icon: createPanelIcon(),
    priority: 1,
  });

  const renderPanel = () => createSourcesPanel({
    responseId: panelData.responseId,
    model: panelData.model,
    sources: panelData.panelSources,
    generatedArtifacts: panelData.generatedArtifacts,
    activity: panelData.activity,
  });

  if (itemHandle.isActive()) {
    itemHandle.open(renderPanel);
  } else {
    itemHandle.prepare(renderPanel);
  }

  metaHost.innerHTML = '';
  metaHost.hidden = true;

  if (decorateInline) {
    decorateInlineSources(row, panelData.sources, {
      allowFallback: false,
      annotationCitations: panelData.annotationCitations,
    });
  }

  const button = ensureSourcesButton(row);
  if (button) {
    button.hidden = false;
    setSourcesButtonContent(button, panelData.panelSources);
    button.onclick = (event) => {
      event.preventDefault();
      event.stopPropagation();
      itemHandle.open(renderPanel);
    };
  }

  row.__assistantSourcePanel = itemHandle;
  row.__assistantSourceData = panelData;
  row.__assistantSourcePayload = payload;
}

export function decorateAssistantInlineSources(row, payload = {}) {
  const sources = normalizeSourcesFromPayload(payload);
  const annotationCitations = getAnnotationCitations(payload);

  decorateInlineSources(row, sources, {
    allowFallback: false,
    annotationCitations,
  });
}

export function decorateAssistantInlineSourcesInContainer(container, payload = {}) {
  const sources = normalizeSourcesFromPayload(payload);
  const annotationCitations = getAnnotationCitations(payload);

  decorateInlineSourcesInAssistantContainer(container, sources, {
    allowFallback: false,
    annotationCitations,
  });
}

export function refreshAssistantInlineSources(row, payload = {}) {
  const content = row?.__assistantContent || row?.querySelector?.('.message-content');
  return refreshAssistantInlineSourcesInContainer(content, payload);
}

export function refreshAssistantInlineSourcesInContainer(container, payload = {}) {
  const sources = normalizeSourcesFromPayload(payload);
  const annotationCitations = getAnnotationCitations(payload);
  return refreshInlineSourcesInContainer(container, sources, annotationCitations);
}

export function preserveAssistantInlineCitationNodes(currentContainer, nextContainer) {
  return preserveInlineCitationNodes(currentContainer, nextContainer);
}

export function collectAssistantInlineSourcesInContainer(container) {
  return collectInlineSourcesInContainer(container);
}
