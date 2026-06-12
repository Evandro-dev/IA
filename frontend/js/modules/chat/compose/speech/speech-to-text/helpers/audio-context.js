// modules/speech/speech-to-text/helpers/audio-context.js
import { showToast } from '/js/utils/feedback/toast.js';

// Estado compartilhado (singleton por aba)
let shared = {
  audioContext: null,
  stream: null,
  // opções padrão de captura (podem ser alteradas via setters abaixo)
  options: {
    echoCancellation: true,
    noiseSuppression: true,
    autoGainControl: true,
    deviceId: null,     // ex.: 'default' ou um deviceId específico
  }
};

function safeCloseShared() {
  try { shared.stream?.getTracks?.().forEach(t => t.stop()); } catch {}
  try { shared.audioContext?.close?.(); } catch {}
  shared.stream = null;
  shared.audioContext = null;
}

/**
 * Atualiza as opções padrão de processamento do microfone.
 * @param {{ echoCancellation?: boolean, noiseSuppression?: boolean, autoGainControl?: boolean }} opts
 */
export function setMicProcessing(opts = {}) {
  shared.options = {
    ...shared.options,
    ...['echoCancellation', 'noiseSuppression', 'autoGainControl'].reduce((acc, k) => {
      if (typeof opts[k] === 'boolean') acc[k] = opts[k];
      return acc;
    }, {})
  };
}

/**
 * Define o deviceId preferido (use null para padrão do sistema).
 * @param {string|null} deviceId
 */
export function setPreferredDeviceId(deviceId) {
  shared.options = { ...shared.options, deviceId: deviceId || null };
}

/**
 * Monta o objeto de constraints de áudio respeitando as opções atuais.
 * Usa forma flexível (boolean) e deixa o navegador negociar.
 */
function buildAudioConstraints(overrides) {
  const opt = { ...shared.options, ...(overrides || {}) };

  const audio = {
    // Alguns navegadores aceitam tanto boolean quanto { ideal/exact }
    echoCancellation: opt.echoCancellation,
    noiseSuppression: opt.noiseSuppression,
    autoGainControl: opt.autoGainControl,
  };

  // Se o chamador passou deviceId, aplica; senão, usa o preferido global (se houver)
  const chosenDeviceId = (overrides && overrides.deviceId !== undefined)
    ? overrides.deviceId
    : opt.deviceId;

  if (chosenDeviceId) {
    audio.deviceId = { ideal: chosenDeviceId };
  }

  // Dicas opcionais (nem todos respeitam):
  // audio.channelCount = { ideal: 1 };
  // audio.sampleRate   = { ideal: 48000 };
  // audio.sampleSize   = { ideal: 16 };

  return { audio };
}

/**
 * Obtém (ou recria) AudioContext, MediaStreamSource e Analyser com base nas opções atuais.
 * @param {boolean} forceRefresh - se true, fecha e reabre a cadeia (troca de device/flags).
 * @param {{ echoCancellation?: boolean, noiseSuppression?: boolean, autoGainControl?: boolean, deviceId?: string|null }} overrides
 */
export async function getAudioChain(forceRefresh = false, overrides = null) {
  // Se pediram refresh, fecha o que estiver aberto para evitar vazamento
  if (forceRefresh && (shared.audioContext || shared.stream)) {
    safeCloseShared();
  }

  if (!shared.audioContext) {
    shared.audioContext = new (window.AudioContext || window.webkitAudioContext)();
  }
  const audioContext = shared.audioContext;
  if (audioContext.state === 'suspended') {
    try { await audioContext.resume(); } catch {}
  }

  if (!shared.stream) {
    try {
      const constraints = buildAudioConstraints(overrides);
      shared.stream = await navigator.mediaDevices.getUserMedia(constraints);
    } catch (err) {
      const msg =
        err?.name === 'NotAllowedError' ? 'Acesso ao microfone negado.' :
        err?.name === 'NotFoundError' ? 'Nenhum microfone encontrado.' :
        err?.name === 'NotReadableError' ? 'Falha ao acessar o microfone. Feche outros apps que o estejam usando.' :
        err?.name === 'OverconstrainedError' ? 'As configurações de áudio pedidas não são suportadas pelo dispositivo.' :
        'Não foi possível acessar o microfone. Verifique permissões.';
      showToast({ message: msg, type: 'error' });
      throw err;
    }
  }

  const stream = shared.stream;
  const source = audioContext.createMediaStreamSource(stream);
  const analyser = audioContext.createAnalyser();
  // fftSize pequena = menor custo e latência suficiente pro visualizador
  analyser.fftSize = 128;
  source.connect(analyser);

  return { audioContext, analyser, source, stream };
}

/**
 * Fecha somente os recursos passados, e limpa o singleton se forem os mesmos.
 */
export function closeAudio({ audioContext, source, stream }) {
  try { source?.disconnect(); } catch {}
  try { stream?.getTracks?.().forEach(t => t.stop()); } catch {}
  try { audioContext?.close?.(); } catch {}

  if (stream && shared.stream === stream) shared.stream = null;
  if (audioContext && shared.audioContext === audioContext) shared.audioContext = null;
}

// Libera hardware ao sair da página (global, uma vez)
window.addEventListener('beforeunload', () => {
  try { shared.stream?.getTracks?.().forEach(t => t.stop()); } catch {}
});


