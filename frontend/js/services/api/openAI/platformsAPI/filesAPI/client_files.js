// frontend\js\services\api\openAI\platformsAPI\filesAPI\client_files.js
const FILES_BASE = '/files';

function buildFilesUrl(endpoint = '') {
	if (!endpoint) return FILES_BASE;
	if (endpoint.startsWith('/files')) return endpoint; // already absolute
	if (endpoint.startsWith('/')) return `${FILES_BASE}${endpoint}`;
	return `${FILES_BASE}/${endpoint}`;
}

const filesClient = {
	async post(endpoint, data = null, options = {}) {
		const url = buildFilesUrl(endpoint);
		const headers = { Accept: 'application/json', ...options.headers };
		let body = data;
		if (data && !(data instanceof FormData) && typeof data === 'object') {
			headers['Content-Type'] = 'application/json';
			body = JSON.stringify(data);
		}

		try {
			// Se o signal já foi abortado ANTES de fazer fetch, retornar null imediatamente
			if (options.signal?.aborted) {
				return null;
			}
			
			const res = await fetch(url, { method: 'POST', headers, body, ...options });
			
			// Se signal foi abortado DEPOIS do fetch completar
			if (options.signal?.aborted) {
				return null;
			}
			
			if (!res.ok) {
				const txt = await res.text();
				throw new Error(`HTTP ${res.status}: ${txt}`);
			}
			return res.status === 204 ? null : res.json();
		} catch (error) {
			// AbortError é TRATADO - retorna null sem relançar
			if (error?.name === 'AbortError') {
				return null;
			}
			console.error('Files API Error:', error);
			throw error;
		}
	},

	async get(endpoint, options = {}) {
		const url = buildFilesUrl(endpoint);
		const headers = { Accept: 'application/json', ...options.headers };
		try {
			// Se o signal já foi abortado ANTES de fazer fetch, retornar null imediatamente
			if (options.signal?.aborted) {
				return null;
			}
			
			const res = await fetch(url, { method: 'GET', headers, ...options });
			
			// Se signal foi abortado DEPOIS do fetch completar
			if (options.signal?.aborted) {
				return null;
			}
			
			if (!res.ok) {
				const txt = await res.text();
				throw new Error(`HTTP ${res.status}: ${txt}`);
			}
			return res.status === 204 ? null : res.json();
		} catch (error) {
			// AbortError é TRATADO - retorna null sem relançar
			if (error?.name === 'AbortError') {
				return null;
			}
			console.error('Files API Error:', error);
			throw error;
		}
	},

	async delete(endpoint, options = {}) {
		const url = buildFilesUrl(endpoint);
		const headers = { Accept: 'application/json', ...options.headers };
		try {
			// Se o signal já foi abortado ANTES de fazer fetch, retornar null imediatamente
			if (options.signal?.aborted) {
				return null;
			}
			
			const res = await fetch(url, { method: 'DELETE', headers, ...options });
			
			// Se signal foi abortado DEPOIS do fetch completar
			if (options.signal?.aborted) {
				return null;
			}
			
			if (!res.ok) {
				const txt = await res.text();
				throw new Error(`HTTP ${res.status}: ${txt}`);
			}
			return res.status === 204 ? null : res.json();
		} catch (error) {
			// AbortError é TRATADO - retorna null sem relançar
			if (error?.name === 'AbortError') {
				return null;
			}
			console.error('Files API Error:', error);
			throw error;
		}
	}
};

// Exportação do filesClient
export { filesClient };
export default filesClient;
