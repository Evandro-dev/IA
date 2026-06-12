// Proxy para compatibilidade de rota: /js/services/api/openAI/client.js
// Re-exporta os clientes nomeados implementados em platformsAPI e responseAPI

export { uploadsClient } from './platformsAPI/uploadsAPI/client_uplads.js';
export { filesClient } from './platformsAPI/filesAPI/client_files.js';
export { stream } from './responseAPI/stream_chat/index.js';
