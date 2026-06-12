// modules/speech/speech-to-text/ui/overlay.js
let keyAbort = null;
let resizeAbort = null;

export function openOverlay({ onCancel, onConfirm }) {
  const inputArea = document.querySelector('.input-area');
  const overlay = document.getElementById('dictation-overlay');
  if (!inputArea || !overlay) {
    console.warn('input-area ou #dictation-overlay não encontrado.');
    return { dotProgressEl: null };
  }

  inputArea.classList.add('dictation-mode');
  overlay.removeAttribute('aria-hidden');
  overlay.removeAttribute('inert');
  overlay.setAttribute('role', 'dialog');
  overlay.setAttribute('aria-modal', 'true');

  const dotTrack = overlay.querySelector('.dot-track');
  const dotProgress = overlay.querySelector('.dot-progress');

  buildWhiteDots(dotTrack);

  const cancelBtn = overlay.querySelector('.dictation-cancel');
  const confirmBtn = overlay.querySelector('.dictation-confirm');

  cancelBtn?.addEventListener('click', () => onCancel?.(), { once: true });
  confirmBtn?.addEventListener('click', () => onConfirm?.(), { once: true });

  cancelBtn?.focus();

  keyAbort?.abort();
  keyAbort = new AbortController();
  overlay.addEventListener(
    'keydown',
    (e) => {
      if (e.key === 'Escape') cancelBtn?.click();
      if (e.key === 'Enter') confirmBtn?.click();
    },
    { signal: keyAbort.signal }
  );

  resizeAbort?.abort();
  resizeAbort = new AbortController();
  window.addEventListener('resize', () => buildWhiteDots(dotTrack), { signal: resizeAbort.signal });

  return { dotProgressEl: dotProgress };
}

export function closeOverlay() {
  const inputArea = document.querySelector('.input-area');
  const overlay = document.getElementById('dictation-overlay');
  const dotProgress = overlay?.querySelector('.dot-progress');

  if (dotProgress) dotProgress.innerHTML = '';

  if (overlay) {
    overlay.setAttribute('aria-hidden', 'true');
    overlay.setAttribute('inert', '');
  }
  inputArea?.classList.remove('dictation-mode');

  resizeAbort?.abort(); resizeAbort = null;
  keyAbort?.abort(); keyAbort = null;
}

function buildWhiteDots(dotTrack) {
  if (!dotTrack) return;
  dotTrack.innerHTML = '';
  const DOT_WIDTH = 5;
  const DOT_GAP = 1;
  const wrapperWidth = dotTrack.parentElement.offsetWidth;
  const totalDots = Math.floor((wrapperWidth + DOT_GAP) / (DOT_WIDTH + DOT_GAP));
  const totalDotsWidth = totalDots * DOT_WIDTH + (totalDots - 1) * DOT_GAP;
  const offsetLeft = (wrapperWidth - totalDotsWidth) / 2;

  for (let i = 0; i < totalDots; i++) {
    const dot = document.createElement('span');
    dot.className = 'dot white';
    dot.style.left = `${offsetLeft + i * (DOT_WIDTH + DOT_GAP)}px`;
    dotTrack.appendChild(dot);
  }
}
