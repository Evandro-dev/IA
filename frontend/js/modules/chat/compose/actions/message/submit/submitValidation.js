import { showToast } from '/js/utils/feedback/toast.js';
import { getErrorInfo } from '../../../../../../utils/feedback/errorMapper.js';
import {
  makeRulesConfig,
  validateBeforeSubmit,
  ERROR_CODES,
} from '../../../../../../utils/files/rules.js';
import { collectOpenAIFileIdsStrict } from './submitHelpers.js';
import { createClipFiles } from '../../../attachments/shared/clipFile.js';

export function validateComposerInput({
  text,
  files,
  codeClips,
  hasFiles,
  hasCode,
  fileInput,
}) {
  if (!text && !hasFiles && !hasCode) {
    const { message, type } = getErrorInfo('no_input');
    showToast({ message, type, duration: 3000 });
    return false;
  }

  if (!hasFiles && !hasCode) return true;

  const cfg = makeRulesConfig({}, fileInput);
  const clipFiles = createClipFiles(codeClips);
  const check = validateBeforeSubmit([...(files || []), ...clipFiles], cfg);
  if (check.ok) return true;

  const status = check.code === ERROR_CODES.TOO_MANY ? 413 : 422;
  const { message, type, debug } = getErrorInfo(check.code, status);
  showToast({ message: `${debug} - ${message}`, type, duration: 3500 });
  return false;
}

export function ensureOpenAIUploads({
  enabled,
  hasFiles,
  hasCode,
  files,
  codeClips,
}) {
  if (!enabled || (!hasFiles && !hasCode)) {
    return [];
  }

  return collectOpenAIFileIdsStrict(files, codeClips);
}
