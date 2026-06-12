// frontend/js/config/aiToggle.js

import { createLoadingDots } from '../modules/chat/components/LoadingDots/LoadingDots.js';
import { setAbortController } from '../modules/chat/compose/actions/message/cancel/cancelProcessing.js';
import { MessageRenderer } from '../modules/chat/compose/actions/message/render/messageRenderer.js'; // ajuste o path

export const USE_AI = false; // Altere para true para habilitar a IA globalmente

export function isAIEnabled() {
  if (typeof window !== 'undefined' && typeof window.__chatUseAI === 'boolean') {
    return window.__chatUseAI;
  }
  return USE_AI;
}

/**
 * Executa uma simulação completa de resposta da IA (com markdown).
 * Retorna true se a simulação foi executada, false se a IA está ligada.
 */
export async function runIfDisabledAI({
  message,
  base64Images,
  base64Files,
  contentElement,        // elemento onde o markdown será inserido (deve ser um container vazio)
  fakeLatencyMs = 2000,
  typingDelay = 20,
  useTyping = false,
}) {
  if (isAIEnabled()) return false;

  const controller = new AbortController();
  const { signal } = controller;
  setAbortController(controller);

  try {
    // 1) Loader
    if (contentElement) {
      contentElement.innerHTML = '';
      contentElement.appendChild(createLoadingDots());
    }

    // 2) Latência fake (cancelável)
    await sleepWithAbort(fakeLatencyMs, signal);
    if (signal.aborted) return true;

    // 3) Prepara container markdown
    if (!contentElement) return true;
    contentElement.innerHTML = ''; // remove loader

    // Garante que o container tenha a classe 'markdown-body'
    if (!contentElement.classList.contains('markdown-body')) {
      contentElement.classList.add('markdown-body');
    }

    // 4) Gera markdown simulado (customizável)
    const simulatedMarkdown = buildSimulatedMarkdown({ message, base64Images, base64Files });

    // 5) Renderiza (com ou sem efeito de digitação)
    if (useTyping) {
      await simulateTypingMarkdown(contentElement, simulatedMarkdown, { delay: typingDelay, signal });
    } else {
      const renderer = new MessageRenderer(contentElement);
      renderer.fullTextBuffer = simulatedMarkdown;
      renderer.finalize();
    }

    if (signal.aborted) {
      contentElement.innerHTML = '⛔ Operação cancelada pelo usuário.';
      return true;
    }
  } catch (err) {
    if (signal.aborted) {
      if (contentElement) contentElement.innerHTML = '⛔ Operação cancelada pelo usuário.';
      return true;
    }
    throw err;
  }
  // Não alteramos o __chatIsProcessing aqui; o submitMessage cuidará disso no finally
  return true;
}

function sleepWithAbort(ms, signal) {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) return reject(new DOMException('Aborted', 'AbortError'));
    const id = setTimeout(resolve, ms);
    signal?.addEventListener('abort', () => {
      clearTimeout(id);
      reject(new DOMException('Aborted', 'AbortError'));
    }, { once: true });
  });
}

function buildSimulatedMarkdown({ base64Images, base64Files }) {
  const parts = [];

  // Informações sobre anexos (se houver)
  if (base64Images?.length) {
    parts.push(`**Imagens anexadas:** ${base64Images.length}\n\n`);
  }
  if (base64Files?.length) {
    parts.push(`**Arquivos anexados:** ${base64Files.length}\n\n`);
  }

  // Conteúdo markdown simulado com tabela e lista numerada
  parts.push(`# Resposta simulada\n\n`);
  parts.push(`Este é um **exemplo** de resposta usando *markdown*.\n\n`);
  parts.push(`\n---\n`);

  // Lista numerada (tópicos)
  parts.push(`## Tópicos numerados:\n`);
  parts.push(`Este é um **exemplo** de resposta usando *lista numeradas*.\n\n`);
  parts.push(`1. Primeiro item\n`);
  parts.push(`2. Segundo item\n`);
  parts.push(`3. Terceiro item\n\n`);
  parts.push(`\n---\n`);

  // Lista (tópicos)
  parts.push(`### Tópicos bullets:\n`);
  parts.push(`- Primeiro item\n`);
  parts.push(`- Segundo item\n`);
  parts.push(`- Terceiro item\n\n`);
  parts.push(`\n---\n`);

  // Tabela markdown
  parts.push(`### Tabela de exemplo:\n`);
  parts.push(`| ID | Nome | Idade | Cidade | Profissão | Salário (R$) | Ativo | Data de cadastro | Site | Telefone | E-mail | Observações |\n`);
  parts.push(`|----|------|-------|--------|-----------|--------------|-------|------------------|------|----------|--------|-------------|\n`);
  parts.push(`| 1 | João | 25 | São Paulo | Engenheiro | 8500.50 | Sim | 2023-05-10 | [joaosite.com](https://joaosite.com) | (11) 99999-1234 | joao@email.com | Nenhuma |\n`);
  parts.push(`| 2 | Maria | 30 | Rio de Janeiro | Médica | 12000.00 | Sim | 2022-11-22 | [mariamed.com](https://mariamed.com) | (21) 98888-5678 | maria@email.com | Especialista em cardiologia |\n`);
  parts.push(`| 3 | Pedro | 22 | Belo Horizonte | Estudante | 0.00 | Não | 2024-01-15 | [pedro.dev](https://pedro.dev) | (31) 97777-9012 | pedro@email.com | Bolsista |\n`);
  parts.push(`| 4 | Ana | 35 | Curitiba | Advogada | 9500.75 | Sim | 2021-09-30 | [ana.adv.br](https://ana.adv.br) | (41) 96666-3456 | ana@email.com | OAB 123456 |\n`);
  parts.push(`| 5 | Carlos | 28 | Salvador | Professor | 5200.00 | Sim | 2023-02-18 | Não possui | (71) 95555-7890 | carlos@email.com | Licenciado em matemática |\n\n`);
  
  // Bloco de código
// Bloco de código
parts.push(`## Calculadora de teste:\n`);
parts.push(
  "```html\n" +
  "<!DOCTYPE html>\n" +
  "<html lang=\"pt-BR\">\n" +
  "<head>\n" +
  "  <meta charset=\"UTF-8\" />\n" +
  "  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\" />\n" +
  "  <title>Calculadora</title>\n" +
  "  <style>\n" +
  "    * {\n" +
  "      box-sizing: border-box;\n" +
  "      font-family: Arial, sans-serif;\n" +
  "    }\n" +
  "\n" +
  "    body {\n" +
  "      margin: 0;\n" +
  "      min-height: 100vh;\n" +
  "      display: flex;\n" +
  "      align-items: center;\n" +
  "      justify-content: center;\n" +
  "      background: #f3f4f6;\n" +
  "    }\n" +
  "\n" +
  "    .calculator {\n" +
  "      width: 320px;\n" +
  "      background: #ffffff;\n" +
  "      border-radius: 16px;\n" +
  "      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.12);\n" +
  "      padding: 16px;\n" +
  "    }\n" +
  "\n" +
  "    .display {\n" +
  "      width: 100%;\n" +
  "      height: 64px;\n" +
  "      border: none;\n" +
  "      outline: none;\n" +
  "      border-radius: 12px;\n" +
  "      background: #f9fafb;\n" +
  "      padding: 12px;\n" +
  "      text-align: right;\n" +
  "      font-size: 28px;\n" +
  "      margin-bottom: 12px;\n" +
  "      color: #111827;\n" +
  "    }\n" +
  "\n" +
  "    .buttons {\n" +
  "      display: grid;\n" +
  "      grid-template-columns: repeat(4, 1fr);\n" +
  "      gap: 10px;\n" +
  "    }\n" +
  "\n" +
  "    button {\n" +
  "      height: 56px;\n" +
  "      border: none;\n" +
  "      border-radius: 12px;\n" +
  "      font-size: 20px;\n" +
  "      cursor: pointer;\n" +
  "      background: #e5e7eb;\n" +
  "      transition: transform 0.08s ease, opacity 0.15s ease;\n" +
  "    }\n" +
  "\n" +
  "    button:hover {\n" +
  "      opacity: 0.9;\n" +
  "    }\n" +
  "\n" +
  "    button:active {\n" +
  "      transform: scale(0.97);\n" +
  "    }\n" +
  "\n" +
  "    .operator {\n" +
  "      background: #dbeafe;\n" +
  "    }\n" +
  "\n" +
  "    .equal {\n" +
  "      background: #111827;\n" +
  "      color: white;\n" +
  "      grid-column: span 2;\n" +
  "    }\n" +
  "\n" +
  "    .clear {\n" +
  "      background: #fee2e2;\n" +
  "    }\n" +
  "  </style>\n" +
  "</head>\n" +
  "<body>\n" +
  "  <div class=\"calculator\">\n" +
  "    <input id=\"display\" class=\"display\" type=\"text\" value=\"\" readonly />\n" +
  "\n" +
  "    <div class=\"buttons\">\n" +
  "      <button class=\"clear\" onclick=\"clearDisplay()\">C</button>\n" +
  "      <button onclick=\"appendValue('(')\">(</button>\n" +
  "      <button onclick=\"appendValue(')')\">)</button>\n" +
  "      <button class=\"operator\" onclick=\"appendValue('/')\">÷</button>\n" +
  "\n" +
  "      <button onclick=\"appendValue('7')\">7</button>\n" +
  "      <button onclick=\"appendValue('8')\">8</button>\n" +
  "      <button onclick=\"appendValue('9')\">9</button>\n" +
  "      <button class=\"operator\" onclick=\"appendValue('*')\">×</button>\n" +
  "\n" +
  "      <button onclick=\"appendValue('4')\">4</button>\n" +
  "      <button onclick=\"appendValue('5')\">5</button>\n" +
  "      <button onclick=\"appendValue('6')\">6</button>\n" +
  "      <button class=\"operator\" onclick=\"appendValue('-')\">−</button>\n" +
  "\n" +
  "      <button onclick=\"appendValue('1')\">1</button>\n" +
  "      <button onclick=\"appendValue('2')\">2</button>\n" +
  "      <button onclick=\"appendValue('3')\">3</button>\n" +
  "      <button class=\"operator\" onclick=\"appendValue('+')\">+</button>\n" +
  "\n" +
  "      <button onclick=\"appendValue('0')\">0</button>\n" +
  "      <button onclick=\"appendValue('.')\">.</button>\n" +
  "      <button class=\"equal\" onclick=\"calculate()\">=</button>\n" +
  "    </div>\n" +
  "  </div>\n" +
  "\n" +
  "  <script>\n" +
  "    const display = document.getElementById('display');\n" +
  "\n" +
  "    function appendValue(value) {\n" +
  "      display.value += value;\n" +
  "    }\n" +
  "\n" +
  "    function clearDisplay() {\n" +
  "      display.value = '';\n" +
  "    }\n" +
  "\n" +
  "    function calculate() {\n" +
  "      try {\n" +
  "        const result = Function('return ' + display.value)();\n" +
  "        display.value = result;\n" +
  "      } catch {\n" +
  "        display.value = 'Erro';\n" +
  "      }\n" +
  "    }\n" +
  "  </script>\n" +
  "</body>\n" +
  "</html>\n" +
  "```\n"
);

  return parts.join('');
}

async function simulateTypingMarkdown(container, markdown, { delay, signal }) {
  const renderer = new MessageRenderer(container);
  const chars = markdown.split('');
  for (let i = 0; i < chars.length; i++) {
    if (signal.aborted) break;
    renderer.onTextDelta({ delta: chars[i] });
    await sleepWithAbort(delay, signal);
  }
}