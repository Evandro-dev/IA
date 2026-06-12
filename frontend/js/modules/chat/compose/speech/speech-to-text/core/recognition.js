// modules/speech/speech-to-text/core/recognition.js
export function createRecognition({
  lang = 'pt-BR',
  onStart,
  onEnd,
  onResult,
  onNoSpeech,
  onError,
  // novos (opcionais) — usados para “armar” o timer só após áudio real
  onAudioStart,
  onSoundStart,
  onSpeechStart
} = {}) {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    console.warn('Reconhecimento de voz não suportado neste navegador.');
    return { start() {}, stop() {} };
  }

  const recognition = new SR();
  recognition.lang = lang;
  recognition.continuous = true;
  recognition.interimResults = true;
  recognition.maxAlternatives = 1; // apenas a melhor hipótese

  // Buffers para melhorar responsividade
  let cumulativeFinal = ''; // tudo que já veio como final
  let interim = '';         // parcial atual
  let lastEmitted = '';     // último texto enviado a onResult

  const emitIfChanged = () => {
    const combined = (cumulativeFinal + (interim ? ' ' + interim : ''))
      .trim()
      .replace(/\s+/g, ' ');
    if (combined && combined !== lastEmitted) {
      lastEmitted = combined;
      try { onResult?.(combined); } catch {}
    }
  };

  recognition.onstart = () => {
    // zera estado sempre que iniciar
    cumulativeFinal = '';
    interim = '';
    lastEmitted = '';
    try { onStart?.(); } catch {}
  };

  // alguns navegadores disparam estes eventos — úteis p/ “acordar” a UI/timer
  recognition.onaudiostart  = () => { try { onAudioStart?.(); } catch {} };
  recognition.onsoundstart  = () => { try { onSoundStart?.(); } catch {} };
  recognition.onspeechstart = () => { try { onSpeechStart?.(); } catch {} };

  recognition.onend = () => {
    // Garante que o último parcial seja emitido antes de encerrar
    emitIfChanged();
    try { onEnd?.(); } catch {}
  };

  recognition.onresult = (event) => {
    // Coleta apenas os resultados novos a partir de resultIndex
    let justFinal = '';
    let justInterim = '';

    for (let i = event.resultIndex; i < event.results.length; i++) {
      const res = event.results[i];
      const text = res[0]?.transcript || '';
      if (res.isFinal) {
        justFinal += text;
      } else {
        justInterim += text;
      }
    }

    if (justFinal) {
      // Acumula finais e limpa parcial (o motor costuma "confirmar" o que estava no parcial)
      cumulativeFinal = (cumulativeFinal + ' ' + justFinal).trim().replace(/\s+/g, ' ');
      interim = '';
    }

    // Atualiza parcial atual (o mais recente substitui o anterior)
    interim = (justInterim || interim).trim().replace(/\s+/g, ' ');

    emitIfChanged();
  };

  recognition.onerror = (event) => {
    const err = event?.error || 'unknown';
    if (err === 'no-speech') {
      try { onNoSpeech?.(); } catch {}
      return;
    }
    try { onError?.(err); } catch {}
  };

  return {
    start() {
      // Reinicia de forma segura e limpa buffers
      try { recognition.abort?.(); } catch {}
      cumulativeFinal = '';
      interim = '';
      lastEmitted = '';
      try { recognition.start(); } catch {}
    },
    stop() {
      // Pede finalização; onend fará um último emit se necessário
      try { recognition.stop(); } catch {}
    }
  };
}
