// frontend/js/modules/chat/telemetry/SVGIcons.js
// SVG Icons para telemetria visual - APENAS SVG, SEM TEXTO

export const SVG_ICONS = {
  // Logos originais (mantidas as mesmas)
  OPENAI: `<svg width="20" height="20" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" style="fill: currentColor;"><path d="M22.282 9.821a6 6 0 0 0-.516-4.91 6.05 6.05 0 0 0-6.51-2.9A6.065 6.065 0 0 0 4.981 4.18a6 6 0 0 0-3.998 2.9 6.05 6.05 0 0 0 .743 7.097 5.98 5.98 0 0 0 .51 4.911 6.05 6.05 0 0 0 6.515 2.9A6 6 0 0 0 13.26 24a6.06 6.06 0 0 0 5.772-4.206 6 6 0 0 0 3.997-2.9 6.06 6.06 0 0 0-.747-7.073M13.26 22.43a4.48 4.48 0 0 1-2.876-1.04l.141-.081 4.779-2.758a.8.8 0 0 0 .392-.681v-6.737l2.02 1.168a.07.07 0 0 1 .038.052v5.583a4.504 4.504 0 0 1-4.494 4.494M3.6 18.304a4.47 4.47 0 0 1-.535-3.014l.142.085 4.783 2.759a.77.77 0 0 0 .78 0l5.843-3.369v2.332a.08.08 0 0 1-.033.062L9.74 19.95a4.5 4.5 0 0 1-6.14-1.646M2.34 7.896a4.5 4.5 0 0 1 2.366-1.973V11.6a.77.77 0 0 0 .388.677l5.815 3.354-2.02 1.168a.08.08 0 0 1-.071 0l-4.83-2.786A4.504 4.504 0 0 1 2.34 7.872zm16.597 3.855-5.833-3.387L15.119 7.2a.08.08 0 0 1 .071 0l4.83 2.791a4.494 4.494 0 0 1-.676 8.105v-5.678a.79.79 0 0 0-.407-.667m2.01-3.023-.141-.085-4.774-2.782a.78.78 0 0 0-.785 0L9.409 9.23V6.897a.07.07 0 0 1 .028-.061l4.83-2.787a4.5 4.5 0 0 1 6.68 4.66zm-12.64 4.135-2.02-1.164a.08.08 0 0 1-.038-.057V6.075a4.5 4.5 0 0 1 7.375-3.453l-.142.08L8.704 5.46a.8.8 0 0 0-.393.681zm1.097-2.365 2.602-1.5 2.607 1.5v2.999l-2.597 1.5-2.607-1.5Z"/></svg>`,
  
  FRONTEND: `<svg width="20" height="20" viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg" style="fill: #e44f26;"><path d="M5.902 27.201 3.655 2h24.69l-2.25 25.197L15.985 30z"/><path style="fill:#f1662a" d="m16 27.858 8.17-2.265 1.922-21.532H16z"/><path style="fill:#ebebeb" d="M16 13.407h-4.09l-.282-3.165H16V7.151H8.25l.074.83.759 8.517H16zm0 8.027-.014.004-3.442-.929-.22-2.465H9.221l.433 4.852 6.332 1.758.014-.004z"/><path style="fill:#fff" d="M15.989 13.407v3.091h3.806l-.358 4.009-3.448.93v3.216l6.337-1.757.046-.522.726-8.137.076-.83zm0-6.256v3.091h7.466l.062-.694.141-1.567.074-.83z"/></svg>`,
  
  BACKEND: `<svg width="20" height="20" viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="bg-a"><stop offset="0" stop-color="#387eb8"/><stop offset="1" stop-color="#366994"/></linearGradient><linearGradient id="bg-b"><stop offset="0" stop-color="#ffe052"/><stop offset="1" stop-color="#ffc331"/></linearGradient></defs><path d="M15.885 2.1c-7.1 0-6.651 3.07-6.651 3.07v3.19h6.752v1H6.545S2 8.8 2 16.005s4.013 6.912 4.013 6.912H8.33v-3.361s-.13-4.013 3.9-4.013h6.762s3.772.06 3.772-3.652V5.8s.572-3.712-6.842-3.712Zm-3.732 2.137a1.214 1.214 0 1 1-1.183 1.244v-.02a1.214 1.214 0 0 1 1.214-1.214Z" style="fill:url(#bg-a)"/><path d="M16.085 29.91c7.1 0 6.651-3.08 6.651-3.08v-3.18h-6.751v-1h9.47S30 23.158 30 15.995s-4.013-6.912-4.013-6.912H23.64V12.4s.13 4.013-3.9 4.013h-6.765S9.2 16.356 9.2 20.068V26.2s-.572 3.712 6.842 3.712h.04Zm3.732-2.147A1.214 1.214 0 1 1 21 26.519v.03a1.214 1.214 0 0 1-1.214 1.214z" style="fill:url(#bg-b)"/></svg>`,
  
  // SETA PARA DIREITA (simples e limpa)
  ARROW_RIGHT: `<svg width="18" height="18" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" style="fill: currentColor;"><path d="m21.71 11.29-7-7a1 1 0 0 0-1.42 1.42l5.3 5.29H3a1 1 0 0 0 0 2h15.59l-5.3 5.29a1 1 0 0 0 0 1.42 1 1 0 0 0 1.42 0l7-7a1 1 0 0 0 0-1.42"/></svg>`,
  
  // SETA PARA ESQUERDA (simples e limpa)
  ARROW_LEFT: `<svg width="18" height="18" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" style="fill: currentColor;"><path d="M21 11H5.41l5.3-5.29a1 1 0 1 0-1.42-1.42l-7 7a1 1 0 0 0 0 1.42l7 7a1 1 0 0 0 1.42 0 1 1 0 0 0 0-1.42L5.41 13H21a1 1 0 0 0 0-2"/></svg>`,
};

/**
 * Determina o fluxo visual baseado no tipo de evento (IDA E VOLTA)
 * @param {string} event - Nome do evento
 * @returns {Object} {svg: string, color: string} - APENAS SVG, SEM LABEL
 */
export function getFlowPath(event) {
  // Detecta respostas (volta)
  const isResponse = event.includes('.response') || event.includes('.received') || event.includes('complete');

  if (event.includes('openai.')) {
    // Backend ↔ OpenAI
    if (isResponse) {
      // OpenAI → Backend (volta) - seta da OpenAI para Backend (←)
      return {
        svg: `${SVG_ICONS.OPENAI} ${SVG_ICONS.ARROW_LEFT} ${SVG_ICONS.BACKEND}`,
        color: '#d29922'
      };
    } else {
      // Backend → OpenAI (ida) - seta do Backend para OpenAI (→)
      return {
        svg: `${SVG_ICONS.BACKEND} ${SVG_ICONS.ARROW_RIGHT} ${SVG_ICONS.OPENAI}`,
        color: '#d29922'
      };
    }
  }

  // Frontend ↔ Backend
  if (isResponse) {
    // Backend → Frontend (volta) - seta do Backend para Frontend (←)
    return {
      svg: `${SVG_ICONS.BACKEND} ${SVG_ICONS.ARROW_LEFT} ${SVG_ICONS.FRONTEND}`,
      color: '#0066cc'
    };
  } else {
    // Frontend → Backend (ida) - seta do Frontend para Backend (→)
    return {
      svg: `${SVG_ICONS.FRONTEND} ${SVG_ICONS.ARROW_RIGHT} ${SVG_ICONS.BACKEND}`,
      color: '#0066cc'
    };
  }
}

/**
 * Retorna apenas o ícone de origem (ainda com label para uso interno)
 * @param {string} event - Nome do evento
 * @returns {Object} {svg: string, label: string, color: string}
 */
export function getOriginIcon(event) {
  if (event.includes('openai.')) {
    return { svg: SVG_ICONS.OPENAI, label: 'OPENAI', color: '#d29922' };
  } else if (event.includes('[BACKEND]')) {
    return { svg: SVG_ICONS.BACKEND, label: 'BACKEND', color: '#3fb950' };
  }
  return { svg: SVG_ICONS.FRONTEND, label: 'FRONTEND', color: '#0066cc' };
}

export default SVG_ICONS;