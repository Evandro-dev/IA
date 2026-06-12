// frontend\js\modules\chat\compose\speech\speech-to-text\ui\audio-visualizer.js
import { getAudioChain, closeAudio } from '../helpers/audio-context.js';
import { bindDeviceMonitor } from '../helpers/device-monitor.js';
import { resetSilenceTimer } from '../core/timeout.js';
import { showToast } from '/js/utils/feedback/toast.js';

const DOT_WIDTH = 4;
const DOT_GAP = 1;
const FRAME_SKIP = 3;

// Limiar “normal”
const RMS_UP = 0.06;
const RMS_DOWN = 0.03;

// Limiar “boot” (mais sensível para pegar “oi”)
const RMS_UP_BOOT = 0.035;
const RMS_DOWN_BOOT = 0.018;

// Filtro exponencial p/ escala visual
const EMA_ALPHA = 0.22;
const SCALE_MAX = 9;
const BASELINE_MAG = 6;

let ctx = null, analyser = null, source = null, stream = null;
let dataArray = null, animationFrameId = null;
let frameCount = 0, emaRms = 0, isAudioDetected = false, isConveyor = false;
let lastDotProgress = null;
let unbindDevice = null;

// Gate: só permitir reset do silêncio após áudio real
let gateSilenceUntilAudio = true;
let allowTimerReset = false; // libera após detectar áudio real

// Janela de boot (mais sensível) — configurável por opção
let bootUntilTs = 0;

/**
 * Espera o DOM “assentar” e ter largura > 0 antes de desenhar.
 */
async function waitForLayout(el) {
  // duas voltas de RAF geralmente são suficientes p/ layout do overlay
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const parent = el?.parentElement;
  if (!parent) return;
  // se ainda não tem largura, aguarda até ~10 tentativas
  let tries = 0;
  while (parent.offsetWidth < 8 && tries < 10) {
    await new Promise(r => requestAnimationFrame(r));
    tries++;
  }
}

/**
 * Inicia o visualizador.
 * @param {HTMLElement} dotProgressEl
 * @param {{ gateSilenceUntilAudio?: boolean, bootMs?: number }} opts
 */
export async function startVisualizer(dotProgressEl, opts = {}) {
  lastDotProgress = dotProgressEl;
  if (!dotProgressEl) return; // sem UI, não inicia

  gateSilenceUntilAudio = opts.gateSilenceUntilAudio ?? true;
  allowTimerReset = gateSilenceUntilAudio ? false : true;

  // Janela de boot: mais sensível por alguns ms p/ capturar “oi” curto
  const bootMs = Math.max(0, Number.isFinite(opts.bootMs) ? opts.bootMs : 300);
  bootUntilTs = performance.now() + bootMs;

  // reset flags de estado visual
  frameCount = 0; emaRms = 0; isAudioDetected = false; isConveyor = false;

  try {
    ({ audioContext: ctx, analyser, source, stream } = await getAudioChain());
  } catch (err) {
    showToast({ message: err?.message || 'Não foi possível acessar o microfone.', type: 'error' });
    document.dispatchEvent(new CustomEvent('dictation:timeout'));
    return;
  }

  dataArray = new Uint8Array(analyser.fftSize);
  document.addEventListener('visibilitychange', onVisChange);

  unbindDevice = bindDeviceMonitor(async () => {
    try {
      ({ audioContext: ctx, analyser, source, stream } = await getAudioChain(true));
      // recria o buffer após trocar o analyser
      dataArray = new Uint8Array(analyser.fftSize);

      // recomeça a detecção e mantém o gate
      isAudioDetected = false;
      isConveyor = false;
      emaRms = 0;
      frameCount = 0;

      if (allowTimerReset) resetSilenceTimer();

      if (!animationFrameId && lastDotProgress) detectVolume(lastDotProgress);
      showToast({ message: 'Microfone atualizado.', type: 'info' });
    } catch (e) {
      console.error(e);
      document.dispatchEvent(new CustomEvent('dictation:timeout'));
    }
  });

  // Espera layout do overlay para evitar largura 0 (sem pontos)
  await waitForLayout(dotProgressEl);

  // NÃO reseta o timer aqui se estamos aguardando áudio real
  if (!gateSilenceUntilAudio) resetSilenceTimer();

  detectVolume(dotProgressEl);
}

export function stopVisualizer() {
  if (animationFrameId) cancelAnimationFrame(animationFrameId);
  animationFrameId = null;

  try { document.removeEventListener('visibilitychange', onVisChange); } catch {}
  if (unbindDevice) { try { unbindDevice(); } catch {} unbindDevice = null; }

  closeAudio({ audioContext: ctx, source, stream });
  ctx = analyser = source = stream = null;
  dataArray = null;
  frameCount = 0; emaRms = 0; isAudioDetected = false; isConveyor = false;
  lastDotProgress = null;

  // reseta gate
  allowTimerReset = false;
  bootUntilTs = 0;
}

function onVisChange() {
  if (document.hidden) {
    if (animationFrameId) {
      cancelAnimationFrame(animationFrameId);
      animationFrameId = null;
    }
    try { ctx?.suspend(); } catch {}
  } else {
    (async () => {
      try { await ctx?.resume(); } catch {}
      if (!animationFrameId && lastDotProgress) detectVolume(lastDotProgress);
      if (allowTimerReset) resetSilenceTimer();
    })();
  }
}

function detectVolume(dotProgress) {
  if (!analyser || !dataArray) return;

  analyser.getByteTimeDomainData(dataArray);
  let sum = 0;
  for (let i = 0; i < dataArray.length; i++) {
    const v = (dataArray[i] - 128) / 128;
    sum += v * v;
  }
  const rms = Math.sqrt(sum / dataArray.length);
  const now = performance.now();

  // EMA só para suavizar a escala visual
  emaRms = EMA_ALPHA * rms + (1 - EMA_ALPHA) * emaRms;

  // Limiar dinâmico: mais sensível durante o boot
  const thrUp = (now < bootUntilTs) ? RMS_UP_BOOT : RMS_UP;
  const thrDown = (now < bootUntilTs) ? RMS_DOWN_BOOT : RMS_DOWN;

  if (!isAudioDetected && rms > thrUp) isAudioDetected = true;
  if (isAudioDetected && rms < thrDown) isAudioDetected = false;

  // libera gate na 1ª detecção de áudio real
  if (!allowTimerReset && isAudioDetected) {
    allowTimerReset = true;
    try { document.dispatchEvent(new CustomEvent('dictation:audio-start')); } catch {}
  }

  // começa esteira de pontos ao detectar áudio
  if (!isConveyor && isAudioDetected) {
    isConveyor = true;

    // gera 1º ponto imediatamente (não espera FRAME_SKIP)
    const mag = BASELINE_MAG + emaRms * 260;
    generateDot(dotProgress, Math.min(SCALE_MAX, Math.max(1, mag / 8)));
    frameCount = 1; // inicia contagem a partir de 1
  }

  // Reseta o timer somente quando permitido (gate liberado) e há energia suficiente
  if (rms > thrDown && (!gateSilenceUntilAudio || allowTimerReset)) {
    resetSilenceTimer();
  }

  if (isConveyor) {
    frameCount++;
    if (frameCount % FRAME_SKIP === 0) {
      const mag = BASELINE_MAG + emaRms * 260;
      generateDot(dotProgress, Math.min(SCALE_MAX, Math.max(1, mag / 8)));
    }
  }

  animationFrameId = requestAnimationFrame(() => detectVolume(dotProgress));
}

function generateDot(dotProgress, scaleY = 1) {
  if (!dotProgress) return;

  const wrapperWidth = dotProgress.parentElement.offsetWidth;
  const totalDots = Math.max(1, Math.floor((wrapperWidth + DOT_GAP) / (DOT_WIDTH + DOT_GAP))); // garante ≥ 1
  const totalDotsWidth = totalDots * DOT_WIDTH + (totalDots - 1) * DOT_GAP;
  const offsetLeft = (wrapperWidth - totalDotsWidth) / 2;

  const dot = document.createElement('span');
  dot.className = 'dot black';
  dot.style.transform = `scaleY(${scaleY})`;
  dot.style.position = 'absolute';

  dotProgress.appendChild(dot);

  while (dotProgress.childElementCount > totalDots) {
    dotProgress.removeChild(dotProgress.firstElementChild);
  }

  const dots = Array.from(dotProgress.children);
  for (let i = 0; i < dots.length; i++) {
    const left = offsetLeft + (totalDots - dots.length + i) * (DOT_WIDTH + DOT_GAP);
    dots[i].style.left = `${left}px`;
  }
}


