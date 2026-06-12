// frontend/js/ui/components/SidePanel/SidePanelHost.js

import { makeSidePanel } from './SidePanel.js';

let __host;

export function getSidePanelHost() {
  if (__host) return __host;

  // 1) Cria o shell
  const panel = makeSidePanel();
  document.body.appendChild(panel.root);

  // 2) tenants (interno)
  const tenants = new Map(); // tenantId -> { id, kind, title, icon, render, node, badge, priority }
  let activeId = null;

  // header/containers
  const header = panel.root.querySelector('.sidepanel-header');
  const contentWrap = panel.root.querySelector('.sidepanel-content');

  // Abas
  const tabs = document.createElement('div');
  tabs.className = 'sidepanel-tabs';
  header.insertBefore(tabs, header.firstChild);

  // Host do conteúdo
  const contentHost = document.createElement('div');
  contentHost.className = 'sidepanel-host';
  contentWrap.innerHTML = '';
  contentWrap.appendChild(contentHost);

  function updateHasTabsFlag() {
    panel.root.classList.toggle('has-tabs', tenants.size > 0);
  }

  // ----------------------------
  // renderTabs “debounced”
  // ----------------------------
  let __tabsDirty = false;
  function scheduleRenderTabs() {
    if (__tabsDirty) return;
    __tabsDirty = true;
    queueMicrotask(() => {
      __tabsDirty = false;
      renderTabsNow();
    });
  }

  function renderTabsNow() {
    tabs.innerHTML = '';

    const list = [...tenants.values()].sort((a, b) => (b.priority || 0) - (a.priority || 0));
    for (const t of list) {
      const btn = document.createElement('button');
      btn.className = 'tab' + (t.id === activeId ? ' active' : '');
      btn.type = 'button';
      btn.title = t.title || t.id;
      btn.innerHTML = `
        ${t.icon ? `<span class="tab-icon">${t.icon}</span>` : ''}
        <span class="tab-title">${t.title || t.id}</span>
        ${t.badge != null ? `<span class="tab-badge">${t.badge}</span>` : ''}
      `;
      btn.addEventListener('click', () => select(t.id));
      tabs.appendChild(btn);
    }

    updateHasTabsFlag();
  }

  function ensureOpen() {
    if (!panel.root.classList.contains('open')) {
      panel.open({ content: contentHost });
    }
  }

  function mountTenantNode(t) {
    if (!t.node) {
      const maybeNode = typeof t.render === 'function' ? t.render() : t.render;
      t.node = maybeNode instanceof HTMLElement ? maybeNode : document.createTextNode('');
    }
    contentHost.innerHTML = '';
    contentHost.appendChild(t.node);
  }

  function select(tenantId) {
    const t = tenants.get(tenantId);
    if (!t) return;
    ensureOpen();
    activeId = tenantId;
    mountTenantNode(t);
    try {
      if (typeof t.onSelect === 'function') {
        t.onSelect({
          tenantId: t.id,
          kind: t.kind,
        });
      }
    } catch {}
    scheduleRenderTabs();
  }

  function closeTenantInternal(tenantId) {
    const wasOpen = panel.root.classList.contains('open');

    if (tenantId && tenants.has(tenantId)) {
      tenants.delete(tenantId);
    }

    if (!tenantId || tenantId === activeId) {
      activeId = null;
      contentHost.innerHTML = '';
    }

    if (tenants.size === 0) {
      panel.close();
    } else {
      const needReselect = wasOpen && (!activeId || !tenants.has(activeId));
      if (needReselect) {
        const [nextId] = tenants.keys();
        if (nextId) select(nextId);
      }
    }

    scheduleRenderTabs();
  }

  // ============================
  // Opção C: IDs canônicos (strict kind)
  // ============================

  function assertKind(kind) {
    const k = String(kind || '').trim();
    if (k !== 'attachment' && k !== 'clip' && k !== 'panel') {
      throw new Error(`SidePanelHost: kind inválido "${k}". Use apenas "attachment" ou "clip".`);
    }
    return k;
  }

  function toTenantId({ kind, id }) {
    const k = assertKind(kind);
    const v = String(id || '').trim();
    if (!v) throw new Error('SidePanelHost: id é obrigatório.');

    if (k === 'clip') return `clip:${v}`;
    if (k === 'panel') return `panel:${v}`;
    return `att:${v}`;
  }

  function applyMeta(t, meta = {}) {
    if (!t) return false;

    let changed = false;

    if (meta.title != null && meta.title !== '' && meta.title !== t.title) {
      t.title = meta.title;
      changed = true;
    }
    if (meta.icon != null && meta.icon !== t.icon) {
      t.icon = meta.icon;
      changed = true;
    }
    if (meta.priority != null && meta.priority !== t.priority) {
      t.priority = meta.priority;
      changed = true;
    }
    if (meta.badge !== undefined && meta.badge !== t.badge) {
      t.badge = meta.badge;
      changed = true;
    }

    return changed;
  }

  function ensureTenant({ kind = 'attachment', id, title = '', icon = '', priority = 0 } = {}) {
    const tenantId = toTenantId({ kind, id });

    let t = tenants.get(tenantId);
    if (!t) {
      t = {
        id: tenantId,
        kind: assertKind(kind),
        title: title || tenantId,
        icon: icon || '',
        priority: priority || 0,
        render: null,
        node: null,
        badge: null,
      };
      tenants.set(tenantId, t);
      scheduleRenderTabs();
      return tenantId;
    }

    // Atualiza metadados se vierem (sem re-render imediato)
    if (applyMeta(t, { title, icon, priority })) {
      scheduleRenderTabs();
    }

    return tenantId;
  }

  /**
   * Registra um item (attachment/clip) e retorna um handle.
   * - Não abre automaticamente.
   */
  function registerItem({ kind = 'attachment', id, title = '', icon = '', priority = 0, onSelect = null } = {}) {
    const resolvedKind = assertKind(kind);
    const tenantId = ensureTenant({ kind: resolvedKind, id, title, icon, priority });
    let preparedRender = null;
    let preparedOnSelect = typeof onSelect === 'function' ? onSelect : null;
    let preparedMeta = {
      title: title || tenantId,
      icon: icon || '',
      priority: priority || 0,
      badge: null,
    };

    function syncPreparedMeta(meta = {}) {
      if (meta.title != null && meta.title !== '') preparedMeta.title = meta.title;
      if (meta.icon != null) preparedMeta.icon = meta.icon;
      if (meta.priority != null) preparedMeta.priority = meta.priority;
      if (meta.badge !== undefined) preparedMeta.badge = meta.badge;
    }

    function getOrCreateTenant() {
      let tenant = tenants.get(tenantId);
      if (tenant) return tenant;

      ensureTenant({
        kind: resolvedKind,
        id,
        title: preparedMeta.title,
        icon: preparedMeta.icon,
        priority: preparedMeta.priority,
      });

      tenant = tenants.get(tenantId);
      if (!tenant) return null;

      tenant.render = preparedRender;
      tenant.node = null;
      tenant.onSelect = preparedOnSelect;
      if (preparedMeta.badge !== undefined) {
        tenant.badge = preparedMeta.badge;
      }
      scheduleRenderTabs();
      return tenant;
    }

    return {
      prepare(renderFnOrNode, opts = {}) {
        preparedRender = renderFnOrNode;
        syncPreparedMeta(opts);
        const t = getOrCreateTenant();
        if (!t) return;
        if (applyMeta(t, preparedMeta)) scheduleRenderTabs();
        t.render = preparedRender;
        t.node = null;
        t.onSelect = preparedOnSelect;
      },

      open(renderFnOrNode, opts = {}) {
        if (renderFnOrNode !== undefined) {
          preparedRender = renderFnOrNode;
        }
        syncPreparedMeta(opts);
        const t = getOrCreateTenant();
        if (!t) return;
        if (applyMeta(t, preparedMeta)) scheduleRenderTabs();

        if (preparedRender !== undefined) {
          t.render = preparedRender;
          t.node = null;
        }
        t.onSelect = preparedOnSelect;
        select(tenantId);
      },

      close() { closeItem({ kind: resolvedKind, id }); },

      setTitle(v) {
        syncPreparedMeta({ title: v });
        const t = getOrCreateTenant();
        if (!t) return;
        if (applyMeta(t, { title: preparedMeta.title })) scheduleRenderTabs();
      },

      setBadge(v) {
        syncPreparedMeta({ badge: v });
        const t = getOrCreateTenant();
        if (!t) return;
        if (applyMeta(t, { badge: preparedMeta.badge })) scheduleRenderTabs();
      },

      setOnSelect(fn) {
        preparedOnSelect = typeof fn === 'function' ? fn : null;
        const t = getOrCreateTenant();
        if (!t) return;
        t.onSelect = preparedOnSelect;
      },

      focus() {
        getOrCreateTenant();
        select(tenantId);
      },
      isActive() { return tenantId === activeId; },
      getTenantId() { return tenantId; }
    };
  }

  /**
   * Fecha/remover item pelo ID canônico.
   */
  function closeItem({ kind = 'attachment', id } = {}) {
    const tenantId = toTenantId({ kind, id });
    closeTenantInternal(tenantId);
  }

  function closeAllItems() {
    tenants.clear();
    activeId = null;
    contentHost.innerHTML = '';
    panel.close();
    scheduleRenderTabs();
  }

  __host = {
    registerItem,
    closeItem,
    closeAllItems,
    isOpen: () => panel.root.classList.contains('open'),
  };

  return __host;
}
