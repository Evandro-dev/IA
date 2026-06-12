export const errorMap = {
  // Erros de entrada inválida
  invalid_file: {
    message: "O arquivo enviado não é válido.",
    type: "error"
  },
  prompt_blocked: {
    message: "O prompt contém instruções não permitidas.",
    type: "warning"
  },
  missing_prompt: {
    message: "O prompt da mensagem é obrigatório.",
    type: "warning"
  },
  no_input: {
    message: "Por favor, digite sua pergunta ou envie um arquivo.",
    type: "info"
  },

  // Erros de uso e limites
  openai_quota: {
    message: "Limite de uso da IA excedido. Tente novamente mais tarde.",
    type: "error"
  },
  too_many_files: {
    message: "Você enviou arquivos demais. O limite é de 5.",
    type: "error"
  },

answer_in_progress: {
  message: "A IA ainda está respondendo. Por favor, aguarde antes de enviar outra pergunta.",
  type: "warning"
},

queue_overflow: {
  message: "Fila de renderização excedeu o limite. A resposta foi descartada.",
  type: "error"
},

  // Erros de resposta da IA
  no_answer: {
    message: "A IA não conseguiu gerar uma resposta para esse conteúdo.",
    type: "info"
  },

  // Erros operacionais
  openai_timeout: {
    message: "A IA demorou muito para responder. Tente novamente.",
    type: "warning"
  },
  external_error: {
    message: "Erro ao se comunicar com serviço externo.",
    type: "error"
  },

  // Validações de arquivos
  unsupported_type: {
    message: "Tipo de arquivo não suportado.",
    type: "error"
  },
  corrupted_file: {
    message: "O arquivo parece estar corrompido ou ilegível.",
    type: "error"
  },

  // Erro interno genérico
  internal_error: {
    message: "Erro inesperado. Tente novamente mais tarde.",
    type: "error"
  },

  // JWT e autenticação
  invalid_token: {
    message: "Token inválido ou expirado.",
    type: "error"
  },
  invalid_scope: {
    message: "Permissão insuficiente para acessar este recurso.",
    type: "error"
  },

  // Health check e monitoramento
  openai_health_check_failed: {
    message: "Falha ao verificar status da API OpenAI.",
    type: "error"
  },
  vector_store_health_failed: {
    message: "Falha ao verificar status do Vector Store.",
    type: "error"
  },
  base_url_unreachable: {
    message: "Falha ao acessar a URL base configurada.",
    type: "error"
  }

};


/**
 * Retorna mensagem amigável com debug embutido.
 *
 * @param {string} errorCode - O código de erro técnico (ex: 'too_many_files')
 * @param {number} [statusCode] - Código HTTP opcional (ex: 413)
 * @returns {{ message: string, type: string }}
 */
export function getErrorInfo(errorCode, statusCode = null) {
  const fallback = {
    message: `Ocorreu um erro desconhecido.`,
    type: "error"
  };

  const mapped = errorMap[errorCode] || fallback;
  const debug = statusCode && errorCode ? `${statusCode}: ${errorCode}` : errorCode ?? 'sem código';

  return {
    message: mapped.message,
    type: mapped.type,
    debug
  };
}

