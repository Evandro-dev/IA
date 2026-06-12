/**
 * @file frontend\js\modules\chat\compose\attachments\preview\previewCaches.js
 *
 * Caches de nÃ³s do preview do composer (UI).
 * Chaves:
 * - __imgCache: attachmentId (file.__uid) => { root, img, url(blob:) }
 * - __docCache: attachmentId (file.__uid) => HTMLElement (ArchivePastePreview root)
 * - __clipCache: clipId (clip.id) => HTMLElement (ArchivePastePreview root)
 *
 * Regras:
 * - Esses caches guardam referÃªncias de DOM e, em imagens, ObjectURLs (blob:).
 * - Cleanup deve ser feito por fluxo de remoÃ§Ã£o/clear (AttachmentDestroyer) para evitar leaks.
 */
export const __imgCache = new Map();  // uid -> { root, img, url }
export const __docCache = new Map();  // uid -> HTMLElement
export const __clipCache = new Map(); // clipId -> HTMLElement
