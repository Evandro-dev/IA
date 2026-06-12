import { resolveFormat } from "../../ui/utils/attachments/attachmentFormat.js";
import {
  detectLanguage,
  languageFromFilename,
  normalizeLanguage,
} from "../../../../modules/chat/lib/lang/detector.js";

export function createDocBadgeSvg(label = "DOC", size = 44, options = {}) {
  const { isCode = false } = options;

  const safe =
    String(label || "DOC")
      .replace(/[^A-Za-z0-9+._-]/g, "")
      .slice(0, 8)
      .toUpperCase() || "DOC";

  const inner = isCode
    ? `
      <path
        d="M10 15.2L8.2 13L10 10.8"
        stroke="currentColor"
        stroke-width="1.55"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
      <path
        d="M14 15.2L15.8 13L14 10.8"
        stroke="currentColor"
        stroke-width="1.55"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
    `
    : `
      <path
        d="M15 11L15 17"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
      <path
        d="M12 12L12 17"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
      <path
        d="M9 14L9 17"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
    `;

  return `
    <svg
      class="archive-docsvg"
      width="${size}"
      height="${size}"
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
      data-label="${safe}"
      data-kind="${isCode ? "code" : "doc"}"
    >
      ${inner}
      <path
        d="M17.8284 6.82843C18.4065 7.40649 18.6955 7.69552 18.8478 8.06306C19 8.4306 19 8.83935 19 9.65685V17C19 18.8856 19 19.8284 18.4142 20.4142C17.8284 21 16.8856 21 15 21H9C7.11438 21 6.17157 21 5.58579 20.4142C5 19.8284 5 18.8856 5 17V7C5 5.11438 5 4.17157 5.58579 3.58579C6.17157 3 7.11438 3 9 3H12.3431C13.1606 3 13.5694 3 13.9369 3.15224C14.3045 3.30448 14.5935 3.59351 15.1716 4.17157L17.8284 6.82843Z"
        stroke="currentColor"
        stroke-width="2"
        stroke-linejoin="round"
      />
    </svg>
  `;
}

function shouldOpenAsCode({ code, filename, file, mime } = {}) {
  if (typeof code === "string") return true;

  const name = String(filename || file?.name || "").trim();
  const m = String(mime || file?.type || "").trim();

  const fromName = normalizeLanguage(languageFromFilename(name) || "");
  if (fromName && fromName !== "txt") return true;

  const guessed = resolveFormat({
    kind: "unknown",
    filename: name,
    mime: m,
    title: "",
    language: null,
  });

  const guessedLanguage = normalizeLanguage(guessed?.language || "");
  return !!(guessedLanguage && guessedLanguage !== "txt");
}

export async function readBlobAsText(fileOrBlob, fallbackSrc = "") {
  if (fileOrBlob && typeof fileOrBlob.text === "function") {
    try {
      return await fileOrBlob.text();
    } catch {}
  }

  if (fallbackSrc && typeof fetch === "function") {
    try {
      const response = await fetch(fallbackSrc);
      return await response.text();
    } catch {}
  }

  return "";
}

export function requireNonEmptyId(label, value) {
  const nextValue = String(value || "").trim();

  if (!nextValue) {
    throw new Error(
      `ArchivePastePreview: ${label} e obrigatorio (modo fail-fast).`,
    );
  }

  return nextValue;
}

export function resolveArchivePreviewModel({
  code,
  langHint = "",
  file,
  mime,
  filename = "",
  clipId = "",
  attachmentId = "",
  title = "",
  panelId = "",
} = {}) {
  const mimeFinal = String(mime || file?.type || "");
  const nameFinal = String(filename || file?.name || "").trim();

  const isCode = shouldOpenAsCode({
    code,
    filename: nameFinal,
    file,
    mime: mimeFinal,
  });

  const fromName = normalizeLanguage(languageFromFilename(nameFinal) || "");

  const langDetected =
    isCode && typeof code === "string"
      ? detectLanguage(
          String(code ?? ""),
          String(langHint || "").trim() || fromName,
        ) || "txt"
      : isCode
        ? normalizeLanguage(langHint || "") || fromName || "txt"
        : null;

  const format = resolveFormat({
    kind: isCode ? "code" : "doc",
    filename: nameFinal,
    title: String(title || ""),
    mime: mimeFinal,
    language: isCode ? langDetected : null,
  });

  const badgeText = format.label || (isCode ? "TXT" : "DOC");

  const displayName =
    format.defaultName ||
    title?.trim() ||
    nameFinal ||
    (isCode ? "code.txt" : "doc");

  const isClip = !!String(clipId || "").trim();
  const panelKey = String(panelId || "").trim();

  const itemKind = panelKey ? "panel" : isClip ? "clip" : "attachment";

  const canonicalId = panelKey
    ? requireNonEmptyId("panelId", panelKey)
    : isClip
      ? requireNonEmptyId("clipId", clipId)
      : requireNonEmptyId("attachmentId", attachmentId);

  return {
    mimeFinal,
    nameFinal,
    isCode,
    fromName,
    langDetected,
    badgeText,
    displayName,
    isClip,
    itemKind,
    canonicalId,
  };
}