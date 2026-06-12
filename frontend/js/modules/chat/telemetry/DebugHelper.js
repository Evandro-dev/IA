// frontend/js/modules/chat/telemetry/DebugHelper.js

import { EVENT_CATALOG, getEventInfo, formatPayload } from './EventCatalog.js';
import { getFlowPath, getOriginIcon } from './SVGIcons.js';
import { formatBytes } from '../../../utils/format/formatFileSize.js';

export class DebugHelper {
  constructor() {
    this.enabled = localStorage.getItem('DEBUG_TELEMETRY') === '1';
    this.logPanel = null;
    this.allLogs = [];
    this.filterMode = 'ALL'; // ALL, FRONTEND, BACKEND, OPENAI, ERRORS
    this.searchTerm = '';
    this.startTime = Date.now();
    if (this.enabled) {
      this._createDebugPanel();
    }
  }

  _getRelativeTime(timestamp) {
    const elapsed = Date.now() - this.startTime;
    const seconds = (elapsed / 1000).toFixed(2);
    return `${seconds}s`;
  }

  _createDebugPanel() {
    const panel = document.createElement('div');
    panel.id = '__telemetry-debug-panel';
    
    // Header
    const header = document.createElement('div');
    header.id = '__telemetry-debug-panel-header';
    const title = document.createElement('span');
    title.id = '__telemetry-debug-panel-header-title';
    title.textContent = 'TELEMETRY DEBUGGER';
    const subtitle = document.createElement('span');
    subtitle.id = '__telemetry-debug-panel-header-subtitle';
    subtitle.textContent = '';
    const closeBtn = document.createElement('button');
    closeBtn.id = '__telemetry-debug-panel-close-btn';
    closeBtn.textContent = '✕';
    closeBtn.onclick = () => {
      localStorage.removeItem('DEBUG_TELEMETRY');
      panel.remove();
      window.location.reload(); // Reload to disconnect WebSocket
    };
    header.appendChild(title);
    header.appendChild(subtitle);
    header.appendChild(closeBtn);
    panel.appendChild(header);
    
    // Tabs
    const tabsContainer = document.createElement('div');
    tabsContainer.id = '__telemetry-debug-tabs';
    
    const tabs = ['ALL', 'FRONTEND', 'BACKEND', 'OPENAI', 'ERRORS'];
    tabs.forEach(tab => {
      const btn = document.createElement('button');
      btn.className = `telemetry-tab-btn ${tab === 'ALL' ? 'active' : ''}`;
      btn.textContent = tab;
      btn.onclick = () => {
        this.filterMode = tab;
        Array.from(tabsContainer.querySelectorAll('button')).forEach(b => {
          b.classList.toggle('active', b.textContent === tab);
        });
        this._renderLogs();
      };
      tabsContainer.appendChild(btn);
    });
    panel.appendChild(tabsContainer);
    
    // Search bar
    const searchContainer = document.createElement('div');
    searchContainer.id = '__telemetry-debug-search';
    const searchInput = document.createElement('input');
    searchInput.id = '__telemetry-debug-search-input';
    searchInput.type = 'text';
    searchInput.placeholder = 'Buscar eventos...';
    searchInput.onkeyup = (e) => {
      this.searchTerm = e.target.value.toLowerCase();
      this._renderLogs();
    };
    searchContainer.appendChild(searchInput);
    panel.appendChild(searchContainer);
    
    // Content area com tabela
    const content = document.createElement('div');
    content.id = '__telemetry-debug-content';
    this.logPanel = content;
    panel.appendChild(content);
    
    // Footer stats com WebSocket status
    const footer = document.createElement('div');
    footer.id = '__telemetry-debug-footer';
    footer.innerHTML = `
      <span class="events-stats">Events: 0 | Filtered: 0</span>
      <span class="websocket-status">
        WebSocket: <span class="status-indicator status-disconnected"></span>
      </span>
    `;
    panel.appendChild(footer);
    
    document.body.appendChild(panel);
    
    // Update status periodically
    this._updateStatusIndicator();
    setInterval(() => this._updateStatusIndicator(), 2000);
  }
  
  _updateStatusIndicator() {
    const footer = document.getElementById('__telemetry-debug-footer');
    if (!footer) return;
    
    const statusIndicator = footer.querySelector('.status-indicator');
    
    if (!statusIndicator) return;
    
    if (window.__telemetry) {
      const status = window.__telemetry.getWebSocketStatus();
      
      let statusClass;
      switch (status) {
        case 'OPEN':
          statusClass = 'status-connected';
          break;
        case 'CONNECTING':
          statusClass = 'status-connecting';
          break;
        case 'CLOSED':
          statusClass = 'status-disconnected';
          break;
        default:
          statusClass = 'status-disconnected';
      }
      
      // Atualizar classes - remova qualquer estilo inline anterior
      statusIndicator.className = 'status-indicator';
      statusIndicator.classList.add(statusClass);
    }
  }

  log(message, source = 'FRONTEND', payload = {}) {
    if (!this.enabled) return;
    
    const logEntry = {
      message,
      source,
      payload,
      timestamp: Date.now(),
      relativeTime: this._getRelativeTime(Date.now()),
      eventInfo: getEventInfo(message)
    };
    
    this.allLogs.push(logEntry);
    if (this.allLogs.length > 100) this.allLogs.shift();
    
    this._renderLogs();
  }

  _renderLogs() {
    if (!this.logPanel) return;
    
    this.logPanel.innerHTML = '';
    
    let filtered = this.allLogs.filter(log => {
      const matchesFilter = 
        this.filterMode === 'ALL' ||
        (this.filterMode === 'ERRORS' && (log.message.includes('error') || log.message.includes('ERROR'))) ||
        (this.filterMode === 'FRONTEND' && log.source === 'FRONTEND') ||
        (this.filterMode === 'BACKEND' && log.source === 'BACKEND') ||
        (this.filterMode === 'OPENAI' && log.source === 'OPENAI');
      
      const matchesSearch = this.searchTerm === '' || 
        log.message.toLowerCase().includes(this.searchTerm) ||
        log.source.toLowerCase().includes(this.searchTerm);
      
      return matchesFilter && matchesSearch;
    });

    // Criar tabela
    const table = document.createElement('table');
    table.className = 'telemetry-table';

    // Header da tabela
    const thead = document.createElement('thead');
    thead.innerHTML = `
      <tr>
        <th>Tempo</th>
        <th>Fluxo</th>
        <th>Status</th>
        <th>Evento</th>
      </tr>
    `;
    table.appendChild(thead);

    // Body da tabela
    const tbody = document.createElement('tbody');

    filtered.forEach((log, visibleIndex) => {
      const flowInfo = getFlowPath(log.message);

      // Determinar status emoji
      let statusEmoji = '⏳';
      if (log.message.includes('error')) statusEmoji = '❌';
      else if (log.message.includes('deleted') || log.message.includes('delete')) statusEmoji = '🗑️';
      else if (log.message.includes('cancelled')) statusEmoji = '⛔';
      else if (log.message.includes('complete') || log.message.includes('finished')) statusEmoji = '✅';

      // Row principal com cells individuais
      const tr = document.createElement('tr');
      tr.className = 'telemetry-row';
      tr.style.setProperty('--flow-color', flowInfo.color);

      // ========== COLUNA 1: TEMPO ==========
      const tdTime = document.createElement('td');
      tdTime.className = 'telemetry-time';
      tdTime.innerHTML = `<span class="telemetry-time-pill">${log.relativeTime}</span>`;
      tr.appendChild(tdTime);

      // ========== COLUNA 2: FLUXO ==========
      const tdFlow = document.createElement('td');
      tdFlow.className = 'telemetry-flow';
      tdFlow.style.color = flowInfo.color;
      // AGORA APENAS SVG, SEM TEXTO!
      tdFlow.innerHTML = `<div class="telemetry-flow-svg">${flowInfo.svg}</div>`;
      tr.appendChild(tdFlow);

      // ========== COLUNA 3: STATUS ==========
      const tdStatus = document.createElement('td');
      tdStatus.className = 'telemetry-status';
      tdStatus.textContent = statusEmoji;
      tr.appendChild(tdStatus);

      // ========== COLUNA 4: EVENTO + EXPANDIR ==========
      const tdEventWrapper = document.createElement('td');
      tdEventWrapper.colSpan = '1';
      tdEventWrapper.className = 'telemetry-event-wrapper';
      tdEventWrapper.innerHTML = `
        <details class="telemetry-details">
          <summary class="telemetry-summary">
            <span class="telemetry-event"><code>${log.message}</code></span>
            <span class="telemetry-expand">
              <svg width="20" height="20" viewBox="0 0 20 20" xmlns="http://www.w3.org/2000/svg">
                <path fill="currentColor" fill-rule="evenodd" d="m7.053 2.158 7.243 7.256a.66.66 0 0 1 .204.483.7.7 0 0 1-.204.497q-3.93 3.834-7.575 7.401c-.125.117-.625.408-1.011-.024-.386-.433-.152-.81 0-.966l7.068-6.908-6.747-6.759q-.369-.509.06-.939.43-.43.962-.04"/>
              </svg>
            </span>
          </summary>
        </details>
      `;
      tr.appendChild(tdEventWrapper);
      tbody.appendChild(tr);

      // ========== ROW SEPARADA PARA CONTEÚDO EXPANDIDO ==========
      const trExpanded = document.createElement('tr');
      trExpanded.className = 'telemetry-details-row';
      
      const tdExpanded = document.createElement('td');
      tdExpanded.colSpan = '4';
      tdExpanded.className = 'telemetry-details-content-cell';
      tdExpanded.innerHTML = `
        <div class="telemetry-details-content">
          <div class="telemetry-description">${log.eventInfo.icon} ${log.eventInfo.description}</div>
          <div class="telemetry-source">Source: ${log.source}</div>
          ${this._renderPayloadTable(log.payload, visibleIndex)}
        </div>
      `;
      trExpanded.appendChild(tdExpanded);
      
      // Associar a row expandida com a details
      const details = tr.querySelector('.telemetry-details');
      if (details) {
        details.addEventListener('toggle', () => {
          if (details.open) {
            trExpanded.style.display = 'table-row';
          } else {
            trExpanded.style.display = 'none';
          }
        });
      }
      
      tbody.appendChild(trExpanded);
    });

    table.appendChild(tbody);
    this.logPanel.appendChild(table);

    // Update footer - apenas estatísticas de eventos
    const footer = document.getElementById('__telemetry-debug-footer');
    if (footer) {
      const eventsStatsSpan = footer.querySelector('.events-stats');
      if (eventsStatsSpan) {
        eventsStatsSpan.textContent = `Events: ${this.allLogs.length} | Filtered: ${filtered.length}`;
      }
    }

    // Atualizar o status do WebSocket
    this._updateStatusIndicator();
  }

  _renderPayloadTable(payload, rowIndex) {
    if (!Object.keys(payload).length) return '<div class="telemetry-no-payload">Sem dados adicionais</div>';

    let html = '<table class="telemetry-payload-table">';
    Object.entries(payload).forEach(([key, value], idx) => {
      // Skip internal metadata fields that start with underscore
      if (key.startsWith('_')) return;
      
      let displayValue = value;
      if (typeof value === 'number') {
        displayValue = formatBytes(value);
      }

      const rowClass = idx % 2 === 0 ? 'even' : 'odd';
      // Adicione data-key para estilização CSS
      html += `
        <tr class="${rowClass}" data-key="${key}">
          <th>${key}</th>
          <td><code>${String(displayValue)}</code></td>
        </tr>
      `;
    });
    html += '</table>';
    return html;
  }

  static getInstance() {
    if (!window.__debugHelper) {
      window.__debugHelper = new DebugHelper();
    }
    return window.__debugHelper;
  }
}

// Auto-enable debug mode by adding `?debug_telemetry=1` to URL (one-time setup)
if (new URLSearchParams(window.location.search).has('debug_telemetry')) {
  localStorage.setItem('DEBUG_TELEMETRY', '1');
  // Remove the parameter from URL to avoid infinite reload loop
  window.history.replaceState({}, document.title, window.location.pathname);
}

export default DebugHelper;