// frontend\js\modules\chat\compose\speech\speech-to-text\core\index.js
import { createRecognition } from './recognition.js';
import { setSilenceMs, resetSilenceTimer, cancelSilenceTimer } from './timeout.js';
import { openOverlay, closeOverlay } from '../ui/overlay.js';
import { startVisualizer, stopVisualizer } from '../ui/audio-visualizer.js';
import { showToast } from '/js/utils/feedback/toast.js';

let __initialized = false;        // Guard de inicialização
let __clickLocked = false;        // Debounce do botão

export function setupSpeechToText(dom, opts = {}) {
  if (__initialized) return;
  __initialized = true;

  const { textarea } = dom || {};
  const {
    silenceMs = 20000,
    debounceMs = 300,
    lang = 'pt-BR',
    startWarmupMs = 120,              // pequena espera antes do SR.start()
    startSilenceOnlyAfterAudio = true,// só contar silêncio após áudio/fala/resultado
    bootMs = 450                      // sensibilidade extra inicial do visualizador
  } = opts;

  const micButton = dom?.micButton ?? document.querySelector('.microphone-button');
  if (!micButton || !textarea) return;

  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    micButton.disabled = true;
    micButton.title = 'Reconhecimento de voz não suportado neste navegador';
    console.warn('Reconhecimento de voz não suportado.');
    return;
  }

  try { setSilenceMs(Number.isFinite(silenceMs) ? silenceMs : 20000); } catch {}

  let recognition = null;
  let latestTranscript = '';
  let micActive = false;
  let closing = false;
  let onTimeoutHandler = null;
  let onEndPromiseResolve = null;

  // flags para iniciar/resetar timer só quando houver áudio real
  let audioDetected = false;
  let firstResultArrived = false;

  const setMicActive = (active) => {
    micActive = active;
    micButton.classList.toggle('active', active);
    micButton.title = active ? 'Clique para parar de ditar' : 'Clique para começar a ditar';
  };

  const unlockClickLater = () => {
    setTimeout(() => { __clickLocked = false; }, Math.max(0, debounceMs || 0));
  };

  const maybeStartSilenceTimer = () => {
    if (!startSilenceOnlyAfterAudio) {
      resetSilenceTimer();
      return;
    }
    // Só inicia/resseta se já houve áudio/fala ou resultado
    if (audioDetected || firstResultArrived) resetSilenceTimer();
  };

  const stopAll = (afterEnd) => {
    if (closing) return;
    closing = true;
    try {
      try { recognition?.stop(); } catch {}
      stopVisualizer();            // libera stream/AudioContext corretamente
      closeOverlay();
      setMicActive(false);
      cancelSilenceTimer();
    } finally {
      if (onTimeoutHandler) {
        document.removeEventListener('dictation:timeout', onTimeoutHandler, { capture: true });
        onTimeoutHandler = null;
      }
      // se foi pedido callback, aguarda onend
      if (afterEnd) {
        onEndPromiseResolve = afterEnd;
      } else {
        closing = false;
      }
    }
  };

  const startAll = async () => {
    audioDetected = false;
    firstResultArrived = false;

    const { dotProgressEl } = openOverlay({
      onCancel: () => stopAll(),
      onConfirm: () => {
        stopAll(() => {
          if (latestTranscript) {
            textarea.value = (textarea.value.trim() + ' ' + latestTranscript).trim();
            textarea.dispatchEvent(new Event('input'));
          }
        });
      }
    }) || { dotProgressEl: null };

    // Se não há UI, não inicia (evita microfone ativo sem overlay)
    if (!dotProgressEl) {
      showToast({ message: 'Não foi possível abrir o overlay de ditado.', type: 'error' });
      setMicActive(false);
      cancelSilenceTimer();
      return;
    }

    startVisualizer(dotProgressEl, {
      gateSilenceUntilAudio: startSilenceOnlyAfterAudio,
      bootMs
    });
    recognition.start();

    // NÃO reseta o timer aqui se estamos aguardando áudio real
    if (!startSilenceOnlyAfterAudio) resetSilenceTimer();

    // Warm-up curto antes do start do SR (evita perda da 1ª palavra)
    await new Promise(r => setTimeout(r, Math.max(0, startWarmupMs)));

    // registra handler global (uma vez por ciclo)
    if (!onTimeoutHandler) {
      onTimeoutHandler = () => {
        showToast({ message: 'Ditado encerrado por inatividade.', type: 'info' });
        stopAll();
      };
      document.addEventListener('dictation:timeout', onTimeoutHandler, { capture: true });
    }
  };

  recognition = createRecognition({
    lang,
    onStart() {
      latestTranscript = '';
      setMicActive(true);
      // Aguardar áudio/resultado para iniciar timer se configurado
    },
    // novos sinais de áudio (nem todos navegadores disparam todos)
    onAudioStart() {
      audioDetected = true;
      maybeStartSilenceTimer();
    },
    onSoundStart() {
      audioDetected = true;
      maybeStartSilenceTimer();
    },
    onSpeechStart() {
      audioDetected = true;
      maybeStartSilenceTimer();
    },
    onEnd() {
      setMicActive(false);
      if (onEndPromiseResolve) {
        onEndPromiseResolve();
        onEndPromiseResolve = null;
      }
      closing = false;
    },
    onResult(text) {
      // já vem com final + parcial do recognition.js novo
      latestTranscript = text;
      firstResultArrived = true;
      maybeStartSilenceTimer();
    },
    onNoSpeech() {
      // trata "no-speech" como inatividade normal
      document.dispatchEvent(new CustomEvent('dictation:timeout'));
    },
    onError(code) {
      const map = {
        'audio-capture': 'Problema ao capturar áudio. Verifique seu microfone.',
        'not-allowed': 'Acesso ao microfone negado no navegador.',
        'aborted': 'Reconhecimento de voz interrompido.',
        'network': 'Erro de rede no reconhecimento de voz.'
      };
      showToast({ message: map[code] || 'O reconhecimento de voz foi encerrado devido a um erro.', type: 'error' });
      stopAll();
    }
  });

  micButton.addEventListener('click', () => {
    if (__clickLocked) return;
    __clickLocked = true;

    if (micActive) {
      stopAll();
    } else {
      startAll();
    }

    unlockClickLater();
  });

  return { stopAll };
}


