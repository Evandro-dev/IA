import { openSSE } from '../../../../transport/sseClient.js';
import { buildStreamUrl } from './streamRequest.js';

/**
 * Stream de chat/IA via SSE (GET).
 *
 * Suporta dois modos de continuidade de contexto da Responses API:
 * - previous_response_id
 * - conversation_id
 *
 * Observacao: nao envie os dois ao mesmo tempo.
 *
 * @param {{
 *   input?: string,
 *   file_ids?: string[],
 *   extras?: Record<string,string|number|boolean>,
 *   previous_response_id?: string,
 *   conversation_id?: string,
 * }} opts
 * @param {Object} handlers - callbacks do SSE (onTextDelta, onTextDone, onBlockOpen, etc.)
 */
export function stream(opts = {}, handlers) {
  const url = buildStreamUrl(opts);
  return openSSE(url, handlers);
}
