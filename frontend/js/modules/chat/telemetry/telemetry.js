// frontend/js/modules/chat/telemetry/telemetry.js
// Telemetry emitter: logs all frontend events, sends to backend for tracking.

import { DebugHelper } from './DebugHelper.js';
import { getOriginIcon } from './SVGIcons.js'; // Removido getFlowPath (não usado aqui)

const __events = []; // Local buffer for debugging (last 50 events)
const debugHelper = DebugHelper.getInstance();
const startTime = Date.now();

// ========== WEBSOCKET CONNECTION ==========
let ws = null;
let wsConnecting = false; // Previne múltiplas tentativas simultâneas
let wsConnected = false;  // Track if already connected
let reconnectAttempts = 0;
const MAX_RECONNECT_ATTEMPTS = 5;
const RECONNECT_DELAY = 2000; // 2 seconds

function connectWebSocket() {
    // Evita múltiplas conexões simultâneas
    if (wsConnecting || wsConnected) {
        // WebSocket already connecting or connected, skipping...
        return;
    }
    
    wsConnecting = true;
    
    // Only connect if debug is enabled
    if (!debugHelper.enabled) {
        wsConnecting = false;
        return;
    }
    
    // Determine WebSocket URL based on current protocol
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/telemetry/ws`;
    
    // Connecting to WebSocket
    
    try {
        ws = new WebSocket(wsUrl);
        
        ws.onopen = () => {
            // WebSocket connected
            reconnectAttempts = 0;
            
            // Subscribe to all events
            ws.send(JSON.stringify({
                type: 'subscribe',
                channels: ['all']
            }));
            
            // Log connection event
            debugHelper.log('websocket.connected', 'SYSTEM', { url: wsUrl });
            wsConnecting = false;
            wsConnected = true;
        };
        
        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                
                // Handle different message types
                if (data.type === 'telemetry') {
                    // Format for debug panel
                    const source = data.source || 'BACKEND';
                    const eventName = data.event || 'unknown.event';
                    const payload = data.payload || {};
                    
                    // Add metadata for display
                    const enhancedPayload = {
                        ...payload,
                        _timestamp: data.timestamp || new Date().toISOString(),
                        _flow: data.flow || 'BE → FE'
                    };
                    
                    // Log to debug panel
                    debugHelper.log(eventName, source, enhancedPayload);
                    
                    // Store in buffer
                    __events.push({
                        event: eventName,
                        source,
                        payload: enhancedPayload,
                        timestamp: new Date().toISOString(),
                        from: 'websocket'
                    });
                    
                    if (__events.length > 50) __events.shift();
                }
                else if (data.type === 'pong') {
                    // Handle pong responses (keepalive)
                    // WebSocket pong received
                }
                else if (data.type === 'subscribed') {
                    // Subscribed to channels
                }
                
            } catch (e) {
                console.error('[TELEMETRY] Failed to parse WebSocket message:', e, event.data);
            }
        };
        
        ws.onclose = (event) => {
            // WebSocket disconnected
            wsConnected = false;
            wsConnecting = false;  // Reset connecting flag for reconnect attempts
            
            // Attempt to reconnect
            if (reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
                reconnectAttempts++;
                // Reconnecting with exponential backoff
                
                setTimeout(() => {
                    connectWebSocket();
                }, RECONNECT_DELAY);
            } else {
                console.error('[TELEMETRY] Max reconnection attempts reached');
                debugHelper.log('websocket.disconnected', 'SYSTEM', {
                    code: event.code,
                    reason: event.reason,
                    attempts: reconnectAttempts
                });
            }
        };
        
        ws.onerror = (error) => {
            console.error('[TELEMETRY] WebSocket error:', error);
            wsConnecting = false;
        };
        
    } catch (error) {
        console.error('[TELEMETRY] Failed to create WebSocket:', error);
        wsConnecting = false;
    }
}

// Initialize WebSocket connection when debug is enabled
if (debugHelper.enabled) {
    // Connect after a short delay to ensure page is loaded
    setTimeout(() => {
        connectWebSocket();
    }, 1000);
}

export const telemetry = {
    emit(event, payload = {}) {
        try {
            const data = { 
                event, 
                payload, 
                timestamp: new Date().toISOString(),
                url: location?.pathname
            };
            
            // Store in local buffer
            __events.push(data);
            if (__events.length > 50) __events.shift();
            
            // Log to debug panel ONLY (no console spam)
            try {
                const originInfo = getOriginIcon(event);
                debugHelper.log(event, originInfo.label, payload);
            } catch (e) {
                console.error('[TELEMETRY] DebugHelper error:', e);
            }

            // Send to backend endpoint (fire-and-forget, non-blocking)
            try {
                const body = JSON.stringify(data);
                if (navigator && typeof navigator.sendBeacon === 'function') {
                    navigator.sendBeacon('/telemetry', new Blob([body], { type: 'application/json' }));
                    return true;
                }
                // Fallback: fetch with keepalive
                fetch('/telemetry', { 
                    method: 'POST', 
                    headers: { 'Content-Type': 'application/json' }, 
                    body,
                    keepalive: true
                }).catch(() => {});
            } catch (e) {
                console.warn('[TELEMETRY] Failed to send to backend:', e);
            }
        } catch (e) {
            console.error('[TELEMETRY] emit() error:', e);
        }
        return false;
    },
    
    // Helper: get last N events for debugging
    getLastEvents(n = 10) {
        return __events.slice(-n);
    },
    
    // Helper: clear buffer
    clear() {
        __events.length = 0;
    },
    
    // WebSocket status
    getWebSocketStatus() {
        if (!ws) return 'NOT_INITIALIZED';
        switch (ws.readyState) {
            case WebSocket.CONNECTING: return 'CONNECTING';
            case WebSocket.OPEN: return 'OPEN';
            case WebSocket.CLOSING: return 'CLOSING';
            case WebSocket.CLOSED: return 'CLOSED';
            default: return 'UNKNOWN';
        }
    },
    
    // Manual reconnection
    reconnect() {
        if (ws) {
            ws.close();
        }
        reconnectAttempts = 0;
        connectWebSocket();
    }
};

// Expose on window for advanced debugging
try { 
    if (typeof window !== 'undefined') {
        window.__telemetry = telemetry;
        
        // Add a simple ping function to test WebSocket
        window.__telemetryPing = () => {
            if (ws && ws.readyState === WebSocket.OPEN) {
                ws.send(JSON.stringify({ type: 'ping' }));
                return 'Ping sent';
            }
            return 'WebSocket not connected';
        };
    }
} catch (e) {}

export default telemetry;