import {
  applyAssistantSources,
  decorateAssistantInlineSourcesInContainer,
  preserveAssistantInlineCitationNodes,
  refreshAssistantInlineSources,
} from '../../../../ui/messages/assistantSources.js';
import { mergeGeneratedArtifacts, mergeSources } from './submitHelpers.js';

export function createLiveSourcesController({ loadingRow }) {
  let payload = null;
  let applyInlineSourcesTimer = null;
  let streamActivityVersion = 0;

  function getPayload() {
    return payload;
  }

  function setPayload(nextPayload) {
    payload = nextPayload && typeof nextPayload === 'object'
      ? nextPayload
      : payload;
    return payload;
  }

  function clearInlineTimer() {
    if (!applyInlineSourcesTimer) return;
    clearTimeout(applyInlineSourcesTimer);
    applyInlineSourcesTimer = null;
  }

  function applyNow({ decorateInline = false } = {}) {
    if (!loadingRow || !payload) return;
    applyAssistantSources(loadingRow, payload, { decorateInline });
  }

  function mergeMetadata(nextPayload) {
    const existingSources = Array.isArray(payload?.sources)
      ? payload.sources
      : [];
    const incomingSources = Array.isArray(nextPayload?.sources)
      ? nextPayload.sources
      : [];
    const mergedSources = mergeSources(existingSources, incomingSources);
    const existingGeneratedArtifacts = Array.isArray(payload?.generated_artifacts)
      ? payload.generated_artifacts
      : [];
    const incomingGeneratedArtifacts = Array.isArray(nextPayload?.generated_artifacts)
      ? nextPayload.generated_artifacts
      : [];
    const mergedGeneratedArtifacts = mergeGeneratedArtifacts(
      existingGeneratedArtifacts,
      incomingGeneratedArtifacts,
    );

    payload = {
      ...(payload || {}),
      ...(nextPayload || {}),
      sources: mergedSources,
      generated_artifacts: mergedGeneratedArtifacts,
      activity: Array.isArray(nextPayload?.activity) ? nextPayload.activity : (payload?.activity || []),
      annotations: Array.isArray(nextPayload?.annotations) ? nextPayload.annotations : (payload?.annotations || []),
      output_items: Array.isArray(nextPayload?.output_items) ? nextPayload.output_items : (payload?.output_items || []),
    };

    return payload;
  }

  function handleAfterTextRender(container) {
    decorateAssistantInlineSourcesInContainer(container, payload || {});
  }

  function refreshInlineNow() {
    if (!loadingRow || !payload) return;
    refreshAssistantInlineSources(loadingRow, payload);
  }

  function handleBeforeTextCommit(nextContainer, currentContainer) {
    preserveAssistantInlineCitationNodes(currentContainer, nextContainer);
  }

  function markTextActivity() {
    streamActivityVersion += 1;
    clearInlineTimer();
  }

  function scheduleInlineSourcesAfterIdle(delay = 700) {
    if (!loadingRow || !payload) return;

    const versionAtSchedule = streamActivityVersion;
    clearInlineTimer();

    applyInlineSourcesTimer = setTimeout(() => {
      applyInlineSourcesTimer = null;
      if (!loadingRow || !payload) return;
      if (versionAtSchedule !== streamActivityVersion) return;
      applyNow({ decorateInline: true });
    }, delay);
  }

  function dispose() {
    clearInlineTimer();
  }

  function reset() {
    payload = null;
    streamActivityVersion = 0;
    clearInlineTimer();

    try {
      loadingRow?.__assistantSourcePanel?.close?.();
    } catch {}

    applyAssistantSources(loadingRow, {}, { decorateInline: false });
  }

  return {
    getPayload,
    setPayload,
    mergeMetadata,
    handleAfterTextRender,
    handleBeforeTextCommit,
    refreshInlineNow,
    markTextActivity,
    applyNow,
    scheduleInlineSourcesAfterIdle,
    reset,
    dispose,
  };
}
