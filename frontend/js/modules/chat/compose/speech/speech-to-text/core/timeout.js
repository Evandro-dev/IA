// modules/speech/speech-to-text/core/timeout.js
let silenceTimer = null;
let silenceMs = 20000; // default 20s

export function startSilenceTimer(ms = silenceMs, onTimeout) {
  silenceMs = ms;
  resetSilenceTimer(onTimeout);
}

export function resetSilenceTimer(onTimeout) {
  if (silenceTimer) clearTimeout(silenceTimer);
  silenceTimer = setTimeout(() => {
    document.dispatchEvent(new CustomEvent('dictation:timeout'));
    onTimeout?.();
  }, silenceMs);
}

export function cancelSilenceTimer() {
  if (silenceTimer) clearTimeout(silenceTimer);
  silenceTimer = null;
}

export function setSilenceMs(ms) {
  silenceMs = ms;
}
