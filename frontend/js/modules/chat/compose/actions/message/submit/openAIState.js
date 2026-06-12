const OPENAI_STATE_STORAGE_KEY = 'chat.openai.chat_state.v1';
const OPENAI_STATE_MODES = new Set(['previous_response_id', 'conversation']);
const DEFAULT_OPENAI_STATE_MODE = 'previous_response_id';

export function readOpenAIState() {
  try {
    const raw = localStorage.getItem(OPENAI_STATE_STORAGE_KEY);
    if (!raw) return {};

    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

export function writeOpenAIState(patch = {}) {
  const current = readOpenAIState();
  const next = {
    ...current,
    ...patch,
    updated_at: Date.now(),
  };

  try {
    localStorage.setItem(OPENAI_STATE_STORAGE_KEY, JSON.stringify(next));
  } catch {}

  window.__chatOpenAIState = next;
  return next;
}

export function clearOpenAIContinuationState({
  clearPreviousResponseId = true,
  clearConversationId = false,
} = {}) {
  const current = readOpenAIState();
  const next = { ...current };

  if (clearPreviousResponseId) {
    delete next.last_response_id;
  }
  if (clearConversationId) {
    delete next.conversation_id;
  }

  next.updated_at = Date.now();

  try {
    localStorage.setItem(OPENAI_STATE_STORAGE_KEY, JSON.stringify(next));
  } catch {}

  window.__chatOpenAIState = next;
  return next;
}

export function applyContinuationRecovery(payload = {}) {
  return clearOpenAIContinuationState({
    clearPreviousResponseId: Boolean(payload?.cleared_previous_response_id),
    clearConversationId: Boolean(payload?.cleared_conversation_id),
  });
}

export function setOpenAIStateMode(nextMode) {
  const mode = String(nextMode || '').trim();

  if (!OPENAI_STATE_MODES.has(mode)) {
    throw new Error(`Modo invalido: ${mode || '(vazio)'}`);
  }

  window.__chatOpenAIStateMode = mode;
  writeOpenAIState({ state_mode: mode });
  return mode;
}

export function getOpenAIStateMode() {
  const external = String(window.__chatOpenAIStateMode || '').trim();
  if (OPENAI_STATE_MODES.has(external)) {
    return external;
  }

  const stored = String(readOpenAIState().state_mode || '').trim();
  if (OPENAI_STATE_MODES.has(stored)) {
    window.__chatOpenAIStateMode = stored;
    return stored;
  }

  return DEFAULT_OPENAI_STATE_MODE;
}

export function clearOpenAIState({ keepMode = true } = {}) {
  const current = readOpenAIState();
  const mode = String(current.state_mode || '').trim();

  if (keepMode && OPENAI_STATE_MODES.has(mode)) {
    const next = {
      state_mode: mode,
      updated_at: Date.now(),
    };

    try {
      localStorage.setItem(OPENAI_STATE_STORAGE_KEY, JSON.stringify(next));
    } catch {}

    window.__chatOpenAIState = next;
    window.__chatOpenAIStateMode = mode;
    return;
  }

  try {
    localStorage.removeItem(OPENAI_STATE_STORAGE_KEY);
  } catch {}

  window.__chatOpenAIState = {};
  delete window.__chatOpenAIStateMode;
}

export function persistOpenAIResponseState(payload) {
  if (!payload || typeof payload !== 'object') return;

  const responseId = String(payload.response_id || '').trim();
  const conversationId = String(payload.conversation_id || '').trim();
  const containerId = String(payload.container_id || '').trim();

  const patch = {};
  if (responseId) patch.last_response_id = responseId;
  if (conversationId) patch.conversation_id = conversationId;
  if (containerId) patch.last_ci_container_id = containerId;

  if (Object.keys(patch).length) {
    writeOpenAIState(patch);
  }
}

export async function ensureConversationId() {
  const stateMode = getOpenAIStateMode();
  if (stateMode !== 'conversation') return '';

  const state = readOpenAIState();
  const existingId = String(state.conversation_id || '').trim();
  if (existingId) return existingId;

  const res = await fetch('/api/ai/conversation', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
  });

  let payload = null;
  try {
    payload = await res.json();
  } catch {
    payload = null;
  }

  if (!res.ok) {
    throw new Error(payload?.detail || payload?.message || 'Nao foi possivel criar uma conversation da OpenAI.');
  }

  const conversationId = String(payload?.conversation_id || '').trim();
  if (!conversationId) {
    throw new Error('A OpenAI nao retornou um conversation_id valido.');
  }

  writeOpenAIState({ conversation_id: conversationId });
  return conversationId;
}

export function getContinuationState() {
  const stateMode = getOpenAIStateMode();
  const state = readOpenAIState();

  const lastResponseId = String(state.last_response_id || '').trim();
  const conversationId = String(state.conversation_id || '').trim();
  const ciContainerId = String(state.last_ci_container_id || '').trim();

  if (stateMode === 'conversation') {
    return {
      stateMode,
      previous_response_id: '',
      conversation_id: conversationId,
      ci_container_id: ciContainerId,
    };
  }

  return {
    stateMode,
    previous_response_id: lastResponseId,
    conversation_id: '',
    ci_container_id: ciContainerId,
  };
}

export function bootOpenAIStateGlobals() {
  const bootState = readOpenAIState();
  window.__chatOpenAIState = bootState;

  const bootMode = String(bootState.state_mode || '').trim();
  if (OPENAI_STATE_MODES.has(bootMode)) {
    window.__chatOpenAIStateMode = bootMode;
  }

  window.__chatGetOpenAIState = readOpenAIState;
  window.__chatSetOpenAIStateMode = setOpenAIStateMode;
  window.__chatResetOpenAIState = (opts) => clearOpenAIState(opts || {});
}
