// modules/speech/speech-to-text/helpers/device-monitor.js
export function bindDeviceMonitor(onDeviceChanged) {
  const md = navigator.mediaDevices;
  if (!md) return () => {};

  const handler = () => { onDeviceChanged?.(); };

  // Preferencial: EventTarget moderno
  if (md.addEventListener) {
    md.addEventListener('devicechange', handler);
    return () => md.removeEventListener('devicechange', handler);
  }

  // Fallback antigo: ondevicechange
  const prev = md.ondevicechange;
  md.ondevicechange = (...args) => {
    try { handler(); } finally { prev?.apply?.(md, args); }
  };
  return () => {
    // Remove apenas nosso handler; restaura o anterior
    md.ondevicechange = prev || null;
  };
}
