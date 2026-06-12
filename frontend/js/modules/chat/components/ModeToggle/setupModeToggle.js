// Encapsula todo o comportamento do toggle de modo (UI/ARIA/animações)
// Usa a mesma estrutura de DOM/CSS que você já tem:
// .mode-toggle-container, .mode-toggle-button, .mode-options-container, .mode-option

export function setupModeToggle(container = document) {
  const toggleContainer = container.querySelector('.mode-toggle-container');
  if (!toggleContainer) return;
  if (toggleContainer.dataset.modeToggleBound === 'true') return;

  const toggleButton = toggleContainer.querySelector('.mode-toggle-button');
  const modeOptionsContainer = toggleContainer.querySelector('.mode-options-container');
  if (!toggleButton || !modeOptionsContainer) return;
  toggleContainer.dataset.modeToggleBound = 'true';

  // Camada para o "ícone voador"
  let flyIcon = toggleContainer.querySelector('.mode-fly-icon');
  if (!flyIcon) {
    flyIcon = document.createElement('div');
    flyIcon.className = 'mode-fly-icon';
    toggleContainer.appendChild(flyIcon);
  }

  const modeOptions = Array.from(modeOptionsContainer.querySelectorAll('.mode-option'));

  // ---------- Constantes ----------
  const SYMBOL_BY_MODE = {
    auto: '#ico-auto',
    thinking: '#ico-thinking',
    fast: '#ico-fast',
  };

  // ---------- Utils ----------
  const cssTimeToMs = (cssTime) => {
    if (!cssTime) return 400;
    const t = String(cssTime).trim();
    if (t.endsWith('ms')) return parseFloat(t);
    if (t.endsWith('s')) return parseFloat(t) * 1000;
    const n = parseFloat(t);
    return Number.isFinite(n) ? n : 400;
  };

  const waitMs = (ms) => new Promise((res) => setTimeout(res, ms));
  const nextFrame = () => new Promise((resolve) => requestAnimationFrame(resolve));

  const addAttr = (el, name) => el.setAttribute(name, '');
  const delAttr = (el, name) => el.removeAttribute(name);
  const hasAttr = (el, name) => el.hasAttribute(name);

  const addMany = (els, name) => els.forEach((el) => addAttr(el, name));

  const visibleOptions = () => modeOptions.filter((o) => !hasAttr(o, 'data-hidden'));
  const mainUseEl = () => toggleButton.querySelector('.mode-icon use');

  let DURS = readDurations();
  function readDurations() {
    const cs = getComputedStyle(toggleContainer);
    return {
      anim: cssTimeToMs(cs.getPropertyValue('--anim-duration')),
      shrink: cssTimeToMs(cs.getPropertyValue('--shrink-duration')),
      stage1: cssTimeToMs(cs.getPropertyValue('--stage1-duration')),
      collapse: cssTimeToMs(cs.getPropertyValue('--collapse-duration')),
    };
  }

  // Respeita prefers-reduced-motion
  const prefersReduced = window.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches;
  if (prefersReduced) {
    DURS = { anim: 0, shrink: 0, stage1: 0, collapse: 0 };
  }

  function readStep() {
    const step = parseFloat(getComputedStyle(toggleContainer).getPropertyValue('--step'));
    return Number.isFinite(step) && step > 0 ? step : 35;
  }

  // ---------- Estado ----------
  let isAnimating = false;
  let currentMode = toggleContainer.dataset.activeMode || 'auto';

  // ---------- Helpers de UI/ARIA ----------
  function setMainIconByMode(mode) {
    const use = mainUseEl();
    if (use && SYMBOL_BY_MODE[mode]) use.setAttribute('href', SYMBOL_BY_MODE[mode]);
  }

  function setMainIconFromOption(option) {
    const mainSvg = toggleButton.querySelector('.mode-icon');
    const optUse = option.querySelector('use');
    if (!mainSvg || !optUse) return;
    const mainUse = mainSvg.querySelector('use');
    if (mainUse) mainUse.setAttribute('href', optUse.getAttribute('href'));
  }

  function resetMainIconStates() {
    const mainIcon = toggleButton.querySelector('.mode-icon');
    if (!mainIcon) return;
    delAttr(mainIcon, 'data-shrinking');
    delAttr(mainIcon, 'data-frozen');
  }

  function syncAria(expanded, activeMode) {
    toggleButton.setAttribute('aria-expanded', expanded ? 'true' : 'false');

    if (!expanded) {
      addAttr(modeOptionsContainer, 'inert');
      modeOptions.forEach((btn) => {
        const isActive = btn.dataset.mode === activeMode;
        btn.setAttribute('role', 'radio');
        btn.setAttribute('aria-checked', isActive ? 'true' : 'false');
        btn.tabIndex = -1;
      });
      return;
    }

    delAttr(modeOptionsContainer, 'inert');
    const vis = visibleOptions();
    vis.forEach((btn) => {
      const isActive = btn.dataset.mode === activeMode;
      btn.setAttribute('role', 'radio');
      btn.setAttribute('aria-checked', isActive ? 'true' : 'false');
      btn.tabIndex = isActive ? 0 : -1;
    });
  }

  function resetOptionStates() {
    delAttr(modeOptionsContainer, 'data-hide-icons');
    modeOptions.forEach((o) => {
      delAttr(o, 'data-shrinking');
      delAttr(o, 'data-picked');
      delAttr(o, 'data-frozen');
      delAttr(o, 'data-keep-visible');
      delAttr(o, 'data-hidden');
    });
  }

  function updateVisibleCount() {
    if (!hasAttr(toggleContainer, 'data-expanded')) {
      toggleContainer.style.removeProperty('--visible-options');
      return;
    }
    toggleContainer.style.setProperty('--visible-options', String(visibleOptions().length));
  }

  // ---------- Handlers globais ----------
  const onDocClick = (e) => {
    if (isAnimating) return;
    if (!toggleContainer.contains(e.target) && hasAttr(toggleContainer, 'data-expanded')) {
      closeAndReset();
      toggleButton.focus({ preventScroll: true });
    }
  };

  const onDocKeydown = (e) => {
    if (isAnimating) return;
    if (!hasAttr(toggleContainer, 'data-expanded')) return;

    const focusable = visibleOptions();
    const currentIndex = focusable.indexOf(document.activeElement);

    if (e.key === 'Escape') {
      e.preventDefault();
      closeAndReset();
      toggleButton.focus({ preventScroll: true });
      return;
    }

    if (['ArrowRight', 'ArrowDown'].includes(e.key)) {
      e.preventDefault();
      const next = focusable[(currentIndex + 1 + focusable.length) % focusable.length] || focusable[0];
      next?.focus();
      return;
    }

    if (['ArrowLeft', 'ArrowUp'].includes(e.key)) {
      e.preventDefault();
      const prev = focusable[(currentIndex - 1 + focusable.length) % focusable.length] || focusable.at(-1);
      prev?.focus();
      return;
    }

    if (e.key === 'Home') {
      e.preventDefault();
      focusable[0]?.focus();
      return;
    }
    if (e.key === 'End') {
      e.preventDefault();
      focusable.at(-1)?.focus();
      return;
    }

    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      const target = document.activeElement;
      if (target && target.classList.contains('mode-option')) {
        handleSwitch(target).catch(finalizeAnimationOnError);
      }
    }
  };

  const addGlobalHandlers = () => {
    document.addEventListener('click', onDocClick);
    document.addEventListener('keydown', onDocKeydown);
  };

  const removeGlobalHandlers = () => {
    document.removeEventListener('click', onDocClick);
    document.removeEventListener('keydown', onDocKeydown);
  };

  function expand() {
    if (isAnimating || hasAttr(toggleContainer, 'data-expanded')) return;

    addAttr(toggleContainer, 'data-expanded');
    addAttr(toggleContainer, 'data-parked');
    addGlobalHandlers();

    // Oculta a opção ativa
    modeOptions.forEach((option) => {
      if (option.dataset.mode === currentMode) addAttr(option, 'data-hidden');
      else delAttr(option, 'data-hidden');
    });

    toggleContainer.style.setProperty('--tx', '0px');
    syncAria(true, currentMode);
    updateVisibleCount();

    const vis = visibleOptions();
    (vis.find((b) => b.dataset.mode === currentMode) || vis[0] || toggleButton)
      ?.focus({ preventScroll: true });
  }

  function collapse() {
    if (!hasAttr(toggleContainer, 'data-expanded')) return;
    delAttr(toggleContainer, 'data-expanded');
    delAttr(toggleContainer, 'data-parked');
    delAttr(toggleContainer, 'data-stage');
    toggleContainer.style.setProperty('--tx', '0px');
    updateVisibleCount();
    removeGlobalHandlers();

    toggleButton.focus({ preventScroll: true });
    addAttr(modeOptionsContainer, 'inert');
  }

  function closeAndReset() {
    collapse();
    resetOptionStates();
    syncAria(false, currentMode);
  }

  function setActiveMode(mode) {
    toggleContainer.dataset.activeMode = mode;
    currentMode = mode;

    if (!isAnimating && !hasAttr(toggleContainer, 'data-expanded')) {
      setMainIconByMode(mode);
    }

    syncAria(hasAttr(toggleContainer, 'data-expanded'), mode);

    try {
      localStorage.setItem('preferredMode', mode);
    } catch (_) { /* noop */ }

    toggleContainer.dispatchEvent(
      new CustomEvent('modechanged', { detail: { mode, source: 'user' } }),
    );
  }

  // Estado inicial do ícone/mode
  try {
    const savedMode = localStorage.getItem('preferredMode');
    if (savedMode && SYMBOL_BY_MODE[savedMode]) {
      setActiveMode(savedMode);
      setMainIconByMode(savedMode);
    } else {
      setActiveMode(currentMode);
      setMainIconByMode(currentMode);
    }
  } catch (_) {
    setActiveMode(currentMode);
    setMainIconByMode(currentMode);
  }

  // ---------- Eventos base ----------
  toggleButton.addEventListener('click', (e) => {
    e.stopPropagation();
    if (isAnimating) return;
    if (!hasAttr(toggleContainer, 'data-expanded')) {
      expand();
    } else {
      closeAndReset();
      toggleButton.focus({ preventScroll: true });
    }
  });

  modeOptions.forEach((option) => {
    option.addEventListener('click', (e) => {
      e.stopPropagation();
      if (isAnimating) return;
      if (!hasAttr(toggleContainer, 'data-expanded')) expand();
      handleSwitch(option).catch(finalizeAnimationOnError);
    });
  });

  let resizeRaf = 0;
  window.addEventListener('resize', () => {
    cancelAnimationFrame(resizeRaf);
    resizeRaf = requestAnimationFrame(() => {
      updateVisibleCount();
    });
  });

  function finalizeAnimationOnError(err) {
    console.error('Erro em handleSwitch:', err);
    flyIcon.innerHTML = '';
    resetOptionStates();
    delAttr(toggleContainer, 'data-animating');
    isAnimating = false;
    removeGlobalHandlers();
  }

  async function handleSwitch(option) {
    const mode = option.dataset.mode;

    if (mode === currentMode) {
      closeAndReset();
      toggleButton.focus({ preventScroll: true });
      return;
    }

    isAnimating = true;
    addAttr(toggleContainer, 'data-animating');

    const STEP = readStep();
    const durs = DURS;

    // Índice visível
    const vis = visibleOptions();
    let targetIndexVisible = vis.indexOf(option);
    if (targetIndexVisible < 0) targetIndexVisible = modeOptions.indexOf(option);

    // 0) estado lógico desde o início
    setActiveMode(mode);

    // 1) mover indicador
    const txToOption = (targetIndexVisible + 1) * STEP;
    toggleContainer.style.setProperty('--tx', `${txToOption}px`);
    delAttr(toggleContainer, 'data-parked');
    await waitMs(durs.anim);

    // 2) encolher não selecionados
    const others = modeOptions.filter((o) => o !== option);
    addMany(others, 'data-shrinking');
    const mainIcon = toggleButton.querySelector('.mode-icon');
    if (mainIcon) addAttr(mainIcon, 'data-shrinking');
    await waitMs(durs.shrink);

    // 3) congelar
    addMany(others, 'data-frozen');
    if (mainIcon) addAttr(mainIcon, 'data-frozen');

    // 4) ícone clicado visível durante recolhimento
    const isMiddleVisible = targetIndexVisible === 0;
    if (isMiddleVisible) addAttr(option, 'data-keep-visible');

    addAttr(modeOptionsContainer, 'data-hide-icons');
    await nextFrame();

    if (isMiddleVisible) {
      toggleContainer.setAttribute('data-stage', '1');
      await waitMs(durs.stage1);
      delAttr(toggleContainer, 'data-stage');
      delAttr(option, 'data-keep-visible');
      await nextFrame();
    }

    // 5) fly icon
    flyIcon.innerHTML = '';
    const clickedSvg = option.querySelector('svg');
    if (clickedSvg) flyIcon.appendChild(clickedSvg.cloneNode(true));

    // 6) marca selecionado (visual)
    addAttr(option, 'data-picked');

    // 7) recolher
    collapse();
    await waitMs(durs.collapse);

    // 8) atualizar ícone principal
    if (SYMBOL_BY_MODE[mode]) setMainIconByMode(mode);
    else setMainIconFromOption(option);

    // 9) limpeza + ARIA
    delAttr(modeOptionsContainer, 'data-hide-icons');

    modeOptions.forEach((o) => {
      delAttr(o, 'data-shrinking');
      delAttr(o, 'data-picked');
      delAttr(o, 'data-frozen');
      delAttr(o, 'data-keep-visible');
      delAttr(o, 'data-hidden');
    });

    resetMainIconStates();
    flyIcon.innerHTML = '';
    syncAria(false, currentMode);

    delAttr(toggleContainer, 'data-animating');
    isAnimating = false;

    toggleButton.focus({ preventScroll: true });
  }

  requestAnimationFrame(updateVisibleCount);
}
