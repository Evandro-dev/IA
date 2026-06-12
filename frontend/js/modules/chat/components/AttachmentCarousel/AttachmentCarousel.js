import { openImageViewer } from '../ImageViewer/ImageViewerHost.js';
import { createAttachmentCarouselLayout } from './attachmentCarouselLayout.js';
import {
  createCarouselNodeFactory,
  partitionCarouselItems,
} from './attachmentCarouselNodes.js';

const LOOP_COPY_COUNT = 3;
const LOOP_MIDDLE_COPY_INDEX = 1;
const SCROLL_SETTLE_MS = 90;
const PEEK_OPEN_DELAY_MS = 180;

function clamp(n, lo, hi) {
  return Math.min(Math.max(n, lo), hi);
}

function mod(n, total) {
  return ((n % total) + total) % total;
}

export function createAttachmentCarousel(
  items,
  { onImageLoad, initialIndex = 0 } = {}
) {
  const original = Array.isArray(items) ? items.slice() : [];
  const { list, oldToNew } = partitionCarouselItems(original);

  const total = list.length;
  const isLoop = total > 1;
  const copyCount = isLoop ? LOOP_COPY_COUNT : 1;
  const carouselPanelScope = `carousel_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;

  const {
    root,
    viewport,
    scroller,
    dots,
    leftHit,
    rightHit,
    prevBtn,
    nextBtn,
  } = createAttachmentCarouselLayout({ isLoop });

  if (total === 0) return root;

  const initOld = clamp(
    Number.isFinite(initialIndex) ? initialIndex : 0,
    0,
    Math.max(original.length - 1, 0)
  );
  const initNew = Number.isFinite(oldToNew[initOld]) ? oldToNew[initOld] : 0;

  const derivedArchiveSrc = new WeakMap();
  const derivedObjectUrls = new Set();
  const allCells = [];
  const middleCellsByReal = new Map();
  const middleStartIndex = isLoop ? total * LOOP_MIDDLE_COPY_INDEX : 0;
  const middleEndIndex = isLoop ? (middleStartIndex + total - 1) : Math.max(total - 1, 0);

  function getArchivePanelId(realIndex) {
    return `${carouselPanelScope}_${realIndex}`;
  }

  function ensureAllArchiveSidePanelItems() {
    const seen = new Set();
    const previews = scroller.querySelectorAll('.archive-preview');

    for (const preview of previews) {
      const tenantId = String(preview?.__sidePanelTenantId || '').trim();
      if (tenantId) {
        if (seen.has(tenantId)) continue;
        seen.add(tenantId);
      }

      try { preview?.__ensureSidePanelItem?.(); } catch {}
    }
  }

  function resolveArchiveSrc(item) {
    if (!item || typeof item !== 'object') return '';
    if (item.src) return item.src;
    if (!(item.file instanceof Blob)) return '';

    const cached = derivedArchiveSrc.get(item);
    if (cached) return cached;

    const url = URL.createObjectURL(item.file);
    derivedArchiveSrc.set(item, url);
    derivedObjectUrls.add(url);
    return url;
  }

  const { makeCell, renderNodeForItem } = createCarouselNodeFactory({
    onImageLoad,
    resolveArchiveSrc,
    ensureAllArchiveSidePanelItems,
    getArchivePanelId,
    onArchivePanelSelect: (realIndex) => scrollToRealIndex(realIndex, 'smooth'),
  });

  for (let copyIndex = 0; copyIndex < copyCount; copyIndex++) {
    for (let realIndex = 0; realIndex < total; realIndex++) {
      const item = list[realIndex];
      const cell = makeCell(
        renderNodeForItem(item, realIndex),
        item?.kind || 'unknown',
        realIndex,
        copyIndex
      );

      scroller.appendChild(cell);
      allCells.push(cell);

      if (copyIndex === LOOP_MIDDLE_COPY_INDEX || !isLoop) {
        middleCellsByReal.set(realIndex, cell);
      }
    }
  }

  const dotButtons = [];
  for (let idx = 0; idx < total; idx++) {
    const b = document.createElement('button');
    b.className = 'dot';
    b.type = 'button';
    b.setAttribute('aria-label', `Ir para item ${idx + 1} de ${total}`);
    b.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      scrollToRealIndex(idx, 'smooth');
    });
    dots.appendChild(b);
    dotButtons.push(b);
  }

  let activeRealIndex = clamp(initNew, 0, total - 1);
  let activeCellIndex = (isLoop ? (total * LOOP_MIDDLE_COPY_INDEX) : 0) + activeRealIndex;
  let scrollTickRaf = 0;
  let settleTimer = 0;
  let resizeRaf = 0;
  let delayedPeekActionTimer = 0;
  const handleResize = () => {
    if (resizeRaf) cancelAnimationFrame(resizeRaf);
    resizeRaf = requestAnimationFrame(() => {
      resizeRaf = 0;
      scrollToRealIndex(activeRealIndex, 'auto');
    });
  };

  function updateVisualState() {
    for (let idx = 0; idx < allCells.length; idx++) {
      const cell = allCells[idx];
      const isActive = idx === activeCellIndex;
      const isPrev = idx === activeCellIndex - 1;
      const isNext = idx === activeCellIndex + 1;

      cell.classList.toggle('is-active', isActive);
      cell.classList.toggle('is-neighbor', isPrev || isNext);
      cell.classList.toggle('is-distant', !isActive && !isPrev && !isNext);
    }
  }

  function updateDots() {
    for (let d = 0; d < dotButtons.length; d++) {
      dotButtons[d].classList.toggle('active', d === activeRealIndex);
    }
  }

  function preloadImage(src) {
    if (!src) return;
    const im = new Image();
    im.decoding = 'async';
    im.src = src;
  }

  function preloadNearby() {
    if (total < 2) return;
    const next = list[mod(activeRealIndex + 1, total)];
    const prev = list[mod(activeRealIndex - 1, total)];
    if (next?.kind === 'image') preloadImage(next.src);
    if (prev?.kind === 'image') preloadImage(prev.src);
  }

  function cellCenter(cell) {
    return cell.offsetLeft + (cell.offsetWidth / 2);
  }

  function viewportCenter() {
    return scroller.scrollLeft + (viewport.clientWidth / 2);
  }

  function centerScrollLeftForCell(cell) {
    return Math.round(cellCenter(cell) - (viewport.clientWidth / 2));
  }

  function scrollToCell(cell, behavior = 'smooth') {
    if (!cell) return;
    scroller.scrollTo({ left: centerScrollLeftForCell(cell), behavior });
  }

  function getClosestCell() {
    const center = viewportCenter();
    let best = null;
    let bestDist = Infinity;

    for (let idx = 0; idx < allCells.length; idx++) {
      const cell = allCells[idx];
      const dist = Math.abs(cellCenter(cell) - center);
      if (dist < bestDist) {
        best = cell;
        bestDist = dist;
      }
    }

    return { cell: best, dist: bestDist };
  }

  function getCellRealIndex(cell) {
    if (!cell) return NaN;
    return Number(cell.getAttribute('data-real-index'));
  }

  function getCellCopyIndex(cell) {
    if (!cell) return NaN;
    return Number(cell.getAttribute('data-copy-index'));
  }

  function getCellIndex(cell) {
    if (!cell) return -1;
    return allCells.indexOf(cell);
  }

  function setActiveCell(cell, { updateVisual = true } = {}) {
    const nextIndex = getCellIndex(cell);
    if (nextIndex >= 0) {
      activeCellIndex = nextIndex;
      if (updateVisual) {
        updateVisualState();
      }
    }
  }

  function setActiveRealIndex(realIndex) {
    if (!Number.isFinite(realIndex)) return;
    const normalized = mod(realIndex, total);
    if (normalized === activeRealIndex) return;

    activeRealIndex = normalized;
    updateDots();
    preloadNearby();
  }

  function syncActiveFromClosest({ requireSnap = false } = {}) {
    const closest = getClosestCell();
    if (!closest.cell) return null;

    const snapEps = Math.max(10, Math.round((viewport.clientWidth || 1) * 0.06));
    if (requireSnap && closest.dist > snapEps) return null;

    const realIndex = getCellRealIndex(closest.cell);
    if (Number.isFinite(realIndex)) {
      setActiveCell(closest.cell);
      setActiveRealIndex(realIndex);
    }

    return closest;
  }

  function realignToMiddleCopy(anchorCell = null) {
    if (!isLoop) return;

    const reference = anchorCell || getClosestCell().cell;
    if (!reference) return;

    const realIndex = getCellRealIndex(reference);
    const copyIndex = getCellCopyIndex(reference);

    if (!Number.isFinite(realIndex) || copyIndex === LOOP_MIDDLE_COPY_INDEX) {
      return;
    }

    const middleCell = middleCellsByReal.get(realIndex);
    if (!middleCell || middleCell === reference) return;

    setActiveCell(middleCell);
    scrollToCell(middleCell, 'auto');
  }

  function scheduleSettleAdjust() {
    if (!isLoop) return;

    if (settleTimer) clearTimeout(settleTimer);
    settleTimer = window.setTimeout(() => {
      settleTimer = 0;
      const closest = syncActiveFromClosest({ requireSnap: false });
      if (closest?.cell) {
        realignToMiddleCopy(closest.cell);
      }
    }, SCROLL_SETTLE_MS);
  }

  function scrollToRealIndex(realIdx, behavior = 'smooth') {
    const normalized = mod(realIdx, total);
    const target = middleCellsByReal.get(normalized);
    if (!target) return;

    setActiveCell(target);
    setActiveRealIndex(normalized);
    scrollToCell(target, behavior);
  }

  function resolveImageSrcFromCell(cell) {
    const openable = cell?.querySelector?.('[data-open-image-viewer]');
    if (!openable) return '';

    const attr = String(openable.getAttribute('data-open-image-viewer') || '').trim();
    if (attr && attr !== 'self') return attr;

    if (openable.tagName === 'IMG' && openable.src) return openable.src;

    const innerImg = openable.querySelector?.('img');
    return innerImg?.src || '';
  }

  function normalizeTargetCellForSmoothFocus(cell) {
    if (!isLoop || !cell) return cell;

    const targetIndex = getCellIndex(cell);
    if (targetIndex < 0) return cell;

    let shift = 0;
    if (targetIndex < middleStartIndex) shift = total;
    else if (targetIndex > middleEndIndex) shift = -total;

    if (!shift) return cell;

    const shiftedActive = allCells[activeCellIndex + shift];
    if (shiftedActive) {
      setActiveCell(shiftedActive, { updateVisual: false });
      scrollToCell(shiftedActive, 'auto');
    }

    return allCells[targetIndex + shift] || cell;
  }

  function focusPeekCell(cell, { openImage = false } = {}) {
    if (!cell) return;

    if (delayedPeekActionTimer) {
      clearTimeout(delayedPeekActionTimer);
      delayedPeekActionTimer = 0;
    }

    const normalizedCell = normalizeTargetCellForSmoothFocus(cell) || cell;

    const realIndex = getCellRealIndex(normalizedCell);
    if (Number.isFinite(realIndex)) {
      setActiveCell(normalizedCell, { updateVisual: false });
      setActiveRealIndex(realIndex);
    }

    scrollToCell(normalizedCell, 'smooth');

    if (!openImage) return;

    const src = resolveImageSrcFromCell(normalizedCell);
    if (!src) return;

    delayedPeekActionTimer = window.setTimeout(() => {
      delayedPeekActionTimer = 0;
      openImageViewer(src);
    }, PEEK_OPEN_DELAY_MS);
  }

  function moveEquivalentActiveCellToOppositeCopyForWrap(delta) {
    if (!isLoop) return;

    if (delta < 0 && activeCellIndex === middleStartIndex) {
      const mirroredIndex = activeCellIndex + total;
      const mirroredCell = allCells[mirroredIndex];
      if (mirroredCell) {
        setActiveCell(mirroredCell, { updateVisual: false });
        scrollToCell(mirroredCell, 'auto');
      }
      return;
    }

    if (delta > 0 && activeCellIndex === middleEndIndex) {
      const mirroredIndex = activeCellIndex - total;
      const mirroredCell = allCells[mirroredIndex];
      if (mirroredCell) {
        setActiveCell(mirroredCell, { updateVisual: false });
        scrollToCell(mirroredCell, 'auto');
      }
    }
  }

  function stepBy(delta) {
    if (!isLoop) return;

    if (!Number.isInteger(activeCellIndex) || activeCellIndex < 0 || activeCellIndex >= allCells.length) {
      syncActiveFromClosest({ requireSnap: false });
    }

    moveEquivalentActiveCellToOppositeCopyForWrap(delta);

    let target = allCells[activeCellIndex + delta];

    if (!target) {
      const fallbackRealIndex = mod(activeRealIndex + delta, total);
      target = middleCellsByReal.get(fallbackRealIndex);
    }

    if (!target) return;

    // Mantem o foco visual no item realmente visivel enquanto o scroll anda.
    // Isso evita a leve "piscada" quando cruzamos o limite do loop e trocamos de copia.
    setActiveCell(target, { updateVisual: false });
    scrollToCell(target, 'smooth');
  }

  function bindNav(el, fn) {
    const activate = (e) => {
      if (!isLoop) return;
      e.preventDefault();
      e.stopPropagation();
      fn();
    };

    el.addEventListener('click', activate);
    el.addEventListener('keydown', (e) => {
      if (e.key !== 'Enter' && e.key !== ' ') return;
      activate(e);
    });
  }

  bindNav(prevBtn, () => stepBy(-1));
  bindNav(nextBtn, () => stepBy(1));
  bindNav(leftHit, () => stepBy(-1));
  bindNav(rightHit, () => stepBy(1));

  scroller.addEventListener('click', (e) => {
    const cell = e.target?.closest?.('.carousel-cell');
    if (!cell) return;

    if (cell.classList.contains('is-active')) return;

    e.preventDefault();
    e.stopPropagation();

    const kind = String(cell.getAttribute('data-kind') || '').trim();
    focusPeekCell(cell, { openImage: kind === 'image' });
  });

  scroller.addEventListener('scroll', () => {
    if (scrollTickRaf) cancelAnimationFrame(scrollTickRaf);
    scrollTickRaf = requestAnimationFrame(() => {
      scrollTickRaf = 0;
      syncActiveFromClosest({ requireSnap: false });
    });

    scheduleSettleAdjust();
  }, { passive: true });

  root.addEventListener('keydown', (e) => {
    if (!isLoop) return;

    if (e.key === 'ArrowLeft') {
      e.preventDefault();
      stepBy(-1);
    }

    if (e.key === 'ArrowRight') {
      e.preventDefault();
      stepBy(1);
    }
  });

  requestAnimationFrame(() => {
    updateVisualState();
    updateDots();
    preloadNearby();
    scrollToRealIndex(activeRealIndex, 'auto');
  });

  window.addEventListener('resize', handleResize, { passive: true });

  root.__carouselCleanup = () => {
    if (scrollTickRaf) {
      cancelAnimationFrame(scrollTickRaf);
      scrollTickRaf = 0;
    }
    if (settleTimer) {
      clearTimeout(settleTimer);
      settleTimer = 0;
    }

    if (delayedPeekActionTimer) {
      clearTimeout(delayedPeekActionTimer);
      delayedPeekActionTimer = 0;
    }
    if (resizeRaf) {
      cancelAnimationFrame(resizeRaf);
      resizeRaf = 0;
    }
    window.removeEventListener('resize', handleResize);

    for (const url of derivedObjectUrls) {
      try { URL.revokeObjectURL(url); } catch {}
    }
    derivedObjectUrls.clear();
  };

  return root;
}
