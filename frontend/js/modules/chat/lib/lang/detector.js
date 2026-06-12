// frontend\js\modules\chat\lib\lang\detector.js


export const LANG_TO_EXT = new Map([
  ['javascript','js'],
  ['typescript','ts'],
  ['tsx','tsx'],
  ['jsx','jsx'],
  ['python','py'],
  ['css','css'],
  ['html','html'],
  ['json','json'],
  ['sql','sql'],
  ['bash','sh'],
  ['yaml','yml'],
  ['markdown','md'],
  ['ini','ini'],
  ['toml','toml'],
  ['xml','xml'],
  ['txt','txt'],
]);

export const EXT_TO_LANG = new Map([
  ['js','javascript'], ['mjs','javascript'], ['cjs','javascript'],
  ['ts','typescript'], ['tsx','tsx'], ['jsx','jsx'],
  ['py','python'],
  ['css','css'],
  ['html','html'], ['htm','html'],
  ['json','json'],
  ['sql','sql'],
  ['sh','bash'], ['bash','bash'],
  ['yml','yaml'], ['yaml','yaml'],
  ['md','markdown'],
  ['ini','ini'],
  ['toml','toml'],
  ['xml','xml'],
  ['txt','txt'],
]);

export function normalizeLanguage(lang) {
  const m = String(lang || '').trim().toLowerCase();
  if (m === 'js') return 'javascript';
  if (m === 'ts') return 'typescript';
  if (m === 'py') return 'python';
  return m || 'txt';
}

/**
 * Nome de exibiÃ§Ã£o (pra UI): JavaScript, TypeScript, MarkDown, etc.
 * Fonte Ãºnica pra evitar duplicaÃ§Ã£o em componentes.
 */
const LANG_TO_DISPLAY = new Map([
  ['javascript', 'JavaScript'],
  ['typescript', 'TypeScript'],
  ['tsx', 'TSX'],
  ['jsx', 'JSX'],
  ['python', 'Python'],
  ['bash', 'Bash'],

  ['css', 'CSS'],
  ['html', 'HTML'],
  ['json', 'JSON'],
  ['sql', 'SQL'],
  ['xml', 'XML'],
  ['yaml', 'YAML'],
  ['ini', 'INI'],
  ['toml', 'TOML'],

  // vocÃª pediu â€œMarkDownâ€
  ['markdown', 'MarkDown'],

  // fallback â€œnormalâ€
  ['txt', 'Text'],
]);

export function displayLanguageName(lang) {
  const canon = normalizeLanguage(lang || '');
  const hit = LANG_TO_DISPLAY.get(canon);
  if (hit) return hit;

  // Title Case simples (pra linguagens futuras)
  if (!canon || canon === 'txt') return 'Text';
  return canon.charAt(0).toUpperCase() + canon.slice(1);
}

export function extFromLanguage(lang) {
  const canon = normalizeLanguage(lang);
  return LANG_TO_EXT.get(canon) || 'txt';
}

export function languageFromFilename(filename) {
  if (!filename) return null;
  const ext = filename.includes('.') ? filename.split('.').pop().toLowerCase() : '';
  return EXT_TO_LANG.get(ext) || null;
}

function stripBom(s) {
  return s && s.charCodeAt(0) === 0xFEFF ? s.slice(1) : s;
}

/** Remove BOM/shebang/header YAML/comentÃ¡rios do topo (sem alterar o texto original). */
export function stripPrologue(input) {
  let s = stripBom(String(input ?? ''));
  let changed = true;
  let guard = 0;
  const patterns = [
    /^\s*<!--[\s\S]*?-->\s*/,      // HTML/XML comment
    /^\s*\/\*[\s\S]*?\*\/\s*/,     // C/JS block comment
    /^\s*\/\/[^\n]*\n?/,           // C/JS line comment
    /^\s*--[^\n]*\n?/,             // SQL line comment
    /^\s*;[^\n]*\n?/,              // INI comment
    /^\s*#(?!\!).*[^\S\r\n]*\n?/,  // # line comment (evita shebang "#!")
    /^\s*\n+/                      // linhas em branco extras
  ];
  while (changed && guard++ < 50) {
    changed = false;
    if (/^#!.*/.test(s)) break; // preserva shebang
    for (const re of patterns) {
      const m = re.exec(s);
      if (m && m.index === 0) {
        s = s.slice(m[0].length);
        changed = true;
      }
      if (changed) break;
    }
  }
  return s;
}

/** HeurÃ­stica: HTML? */
export function looksLikeHtmlCode(text) {
  const s = String(text || '').trim();
  if (!s) return false;
  if (/<!DOCTYPE\s+html>/i.test(s)) return true;
  if (/<(html|head|body|div|span|script|style|link|meta|section|header|footer|main)\b/i.test(s)) return true;
  if (/<[a-z][\s\S]*>[\s\S]*<\/[a-z]+>/i.test(s)) return true;
  return false;
}

/** HeurÃ­stica principal: retorna linguagem canÃ´nica (ex.: 'javascript', 'css', 'python', 'txt'). */
export function detectLanguage(code, hint = '') {
  const h = normalizeLanguage(hint).replace(/^language-/, '').replace(/^\./, '');
  if (h && h !== 'txt') return h;

  const s = stripPrologue(String(code || ''));
  const head = s.slice(0, 6000);

  // HTML/XML
  if (looksLikeHtmlCode(head)) return /^<\?xml|<\/(svg|path|g)\b/i.test(head) ? 'xml' : 'html';

  // JSON (com tolerÃ¢ncia a comentÃ¡rios)
  const jsonTrim = head.trim();
  if ((jsonTrim.startsWith('{') || jsonTrim.startsWith('['))) {
    try {
      const noComments = jsonTrim
        .replace(/\/\*[\s\S]*?\*\//g, '')
        .replace(/(^|\s)\/\/.*$/gm, '');
      JSON.parse(noComments);
      return 'json';
    } catch {}
  }

  // YAML / INI / TOML
  if (/^---\s*[\r\n]/.test(head) || (/^[\s-]*[A-Za-z0-9_.-]+\s*:\s*.+/m.test(head) && !/[{};()]/.test(head))) {
    return 'yaml';
  }
  if (/^\s*\[[^\]]+\]\s*$/m.test(head) && /^\s*[A-Za-z0-9_.-]+\s*=\s*.+/m.test(head)) return 'ini';
  if (/^\s*[A-Za-z0-9_.-]+\s*=\s*.+/m.test(head) && /^\s*\[[^\]]+\]\s*$/m.test(head)) return 'toml';

  // Shebang
  if (/^#!.*\b(node|bash|sh|zsh|python3?|php|ruby)\b/.test(head)) {
    if (/python/.test(head)) return 'python';
    if (/node/.test(head)) return 'javascript';
    if (/php/.test(head)) return 'php';
    if (/ruby/.test(head)) return 'ruby';
    return 'bash';
  }

  // SQL
  if (/\b(SELECT|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|WITH)\b/i.test(head) && /\bFROM\b/i.test(head)) return 'sql';

  // CSS (regras + chaves + @media/@keyframes)
  const cssScore = (head.match(/:[^;]+;/g) || []).length
                 + Math.min((head.match(/[{}]/g) || []).length, 4)
                 + (head.match(/@media|@keyframes|:root|--[a-zA-Z-]+:/g) || []).length;

  // JS/TS
  const jsKw = (head.match(/\b(import|export|from|require|module\.exports|class|new|function|return|const|let|var|=>|console\.)\b/g) || []).length;
  const tsKw = (head.match(/\binterface|type\s+[A-ZA-Z_]\w*|implements\b/g) || []).length;
  const jsOps = Math.min((head.match(/[{}();=><[\]]/g) || []).length, 8);
  const jsScore = jsKw * 2 + tsKw * 2 + jsOps;

  // Python
  const pyScore = ((head.match(/\b(def|class|import|from|return|None|True|False|print|self)\b/g) || []).length) * 2
                + (head.match(/:\n( {2,}|\t)/g) || []).length;

  // Bash
  const shScore = (head.startsWith('#!') && /sh|bash/.test(head.slice(0,80)) ? 3 : 0)
                + ((head.match(/\b(echo|cd|ls|grep|awk|sed|export|source|if|then|fi)\b/g) || []).length);

  // Outros formatos
  const xmlScore  = ((head.match(/^<\?xml\b/g) || []).length) + ((head.match(/<\/[A-Za-z][A-Za-z0-9:_-]*>\s*$/gm) || []).length);
  const mdScore   = ((head.match(/^#{1,6}\s.+$/gm) || []).length) + ((head.match(/```[a-zA-Z0-9_-]*\s*$/gm) || []).length);

  if (jsScore >= Math.max(cssScore + 2, pyScore + 2, shScore + 2)) {
    if (tsKw >= 1) return 'typescript';
    if (/\.(tsx|jsx)\b/.test(head) || /<\w+[^>]*>\s*{.*}\s*<\/\w+>/s.test(head)) {
      if (/\binterface\b|\btype\b|\benum\b/.test(head)) return 'tsx';
      return 'jsx';
    }
    return 'javascript';
  }

  if (cssScore >= Math.max(pyScore, shScore) + 1) return 'css';
  if (pyScore  >= Math.max(cssScore, shScore) + 1) return 'python';
  if (shScore  >= 3) return 'bash';
  if (xmlScore >= 2) return 'xml';
  if (mdScore  >= 2) return 'markdown';

  return 'txt';
}
