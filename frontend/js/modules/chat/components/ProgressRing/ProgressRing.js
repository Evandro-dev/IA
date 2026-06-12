// ProgressRing.js
// - O arco cresce conforme a % (stroke-dashoffset)
// - A grossura/cor do arco são controladas APENAS via CSS (.progress-ring-fill)

export function createProgressRing({
  value = 0,
  showLabel = true,
  ariaLabel = 'Progresso',
  status = 'uploading'
} = {}) {
  const root = document.createElement('div');
  root.className = 'progress-ring';
  root.setAttribute('role', 'img');
  if (ariaLabel) root.setAttribute('aria-label', ariaLabel);

  // Geometria do SVG (o tamanho real do ring vem do CSS do container)
  const viewBoxSize = 16;
  const center = viewBoxSize / 2; // 8

  // Raio do arco (folga suficiente para strokes ~até 3.2px sem cortar)
  const ringRadius = 6.4;
  const circumference = 2 * Math.PI * ringRadius;
  const dashArray = `${circumference} ${circumference}`;

  const baseRotation = -90; // começa em cima (12h)

  function clampPct(p) {
    if (p == null || Number.isNaN(p)) return 0;
    return Math.max(0, Math.min(100, Math.round(Number(p))));
  }

  // Em 0%, mostra um “micro traço”
  const minVisiblePct = 1; // 1% do círculo

  function offsetForPct(pct) {
    const p = clampPct(pct);
    if (p >= 100) return 0;

    const visiblePct = (p === 0) ? minVisiblePct : p;
    return circumference * (1 - visiblePct / 100);
  }

  const initial = clampPct(value);
  const initialOffset = offsetForPct(initial);

  const svgHTML = `
    <svg class="progress-ring-svg" width="100%" height="100%" viewBox="0 0 ${viewBoxSize} ${viewBoxSize}" aria-hidden="true">
      <defs>
        <style>
          .pr-bg { fill: #000; }
          .pr-outline { fill: #1f1f1f; }
        </style>
      </defs>

      <circle class="pr-bg" cx="${center}" cy="${center}" r="${center}" />
      <path class="pr-outline" d="M15.76 8A7.76 7.76 0 1 1 .238 7.998 7.76 7.76 0 0 1 15.76 8M8 1.01a6.99 6.99 0 1 0 .001 13.981A6.99 6.99 0 0 0 8 1.01"/>

      <circle
        class="progress-ring-fill"
        cx="${center}"
        cy="${center}"
        r="${ringRadius}"
        stroke-dasharray="${dashArray}"
        stroke-dashoffset="${initialOffset}"
        transform="rotate(${baseRotation} ${center} ${center})"
      />

      ${
        showLabel
          ? `<text class="progress-ring-text" text-anchor="middle" dominant-baseline="central" x="${center}" y="${center}">${initial}</text>`
          : ''
      }
    </svg>
  `;

  const svgContainer = document.createElement('div');
  svgContainer.className = 'progress-ring-svg-container';
  svgContainer.innerHTML = svgHTML;
  root.appendChild(svgContainer);

  const svgEl = svgContainer.querySelector('svg');
  const fillCircle = svgEl?.querySelector?.('.progress-ring-fill');
  const textEl = svgEl?.querySelector?.('.progress-ring-text');

  function setValue(next) {
    const pct = clampPct(next);
    const offset = offsetForPct(pct);

    if (fillCircle) {
      fillCircle.setAttribute('stroke-dasharray', dashArray);
      fillCircle.setAttribute('stroke-dashoffset', String(offset));
      // garante atualização mesmo se alguém mexer em attrs
      fillCircle.style.setProperty('stroke-dasharray', dashArray);
      fillCircle.style.setProperty('stroke-dashoffset', String(offset));
    }

    if (textEl && showLabel) {
      textEl.textContent = `${pct}`;
    }

    root.setAttribute('aria-valuenow', String(pct));
    root.setAttribute('aria-valuemin', '0');
    root.setAttribute('aria-valuemax', '100');
  }

  function setStatus(s) {
    root.classList.remove('is-uploading', 'is-completed', 'is-error', 'is-cancelled', 'is-indeterminate');
    if (!s) s = 'uploading';
    root.classList.add(`is-${String(s).toLowerCase()}`);
  }

  function destroy() {
    try { root.remove(); } catch {}
  }

  setValue(initial);
  setStatus(status);

  return { root, setValue, setStatus, destroy, getSvgEl: () => svgEl };
}