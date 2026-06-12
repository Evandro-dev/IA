// Handler minimalista: delega toda a validação ao ingestFiles.
import { ingestFiles } from '../../ingest/ingest.js';

/**
 * Handler para mudanças no <input type="file">.
 * @param {Event & { target: HTMLInputElement }} e
 */
export function handleFileInputChange(e) {
  const inputEl = /** @type {HTMLInputElement} */ (e.target);
  const dom = window.__chatDomRefs || {};

  const files = Array.from(inputEl.files || []);
  if (files.length === 0) return;

  ingestFiles(files, inputEl, dom);

  // Libera a seleção do mesmo arquivo novamente
  inputEl.value = '';
}
