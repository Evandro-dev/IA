import { collectAttachments } from '../../../attachments/state/FilesState.js';

export function getComposerInput(dom) {
  const text = String(dom?.textarea?.value || '').trim();
  const { files, codeClips } = collectAttachments();

  return {
    text,
    files,
    codeClips,
    hasFiles: files.length > 0,
    hasCode: codeClips.length > 0,
  };
}
