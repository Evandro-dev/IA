// frontend/js/modules/chat/telemetry/EventCatalog.js
// Catálogo de eventos com descrições e campos esperados

import { formatBytes } from '../../../utils/format/formatFileSize.js';

export const EVENT_CATALOG = {
  // ==================== FRONTEND UPLOAD EVENTS ====================
  'ingest.files.start': {
    category: 'FRONTEND',
    description: 'Usuário iniciou seleção de arquivos (input change)',
    fields: {
      count: 'Número de arquivos selecionados',
      source: 'Origem (input, paste, drag)'
    },
    icon: '📂'
  },
  
  'ingest.files.validated': {
    category: 'FRONTEND',
    description: 'Arquivos foram validados conforme regras (tamanho, tipo, limite)',
    fields: {
      accepted: 'Quantidade de arquivos aceitos',
      rejected: 'Quantidade rejeitados',
      limitHit: 'Se limite de arquivos foi atingido'
    },
    icon: '✔️'
  },

  'ingest.file.adding': {
    category: 'FRONTEND',
    description: 'Arquivo individual está sendo adicionado ao estado',
    fields: {
      name: 'Nome do arquivo',
      size: 'Tamanho em bytes',
      type: 'MIME type'
    },
    icon: '📥'
  },

  'ingest.preview.syncing': {
    category: 'FRONTEND',
    description: 'Estado de arquivos foi sincronizado com input file',
    fields: {
      totalFiles: 'Total de arquivos sincronizados'
    },
    icon: '🔄'
  },

  'ingest.preview.updating': {
    category: 'FRONTEND',
    description: 'Visual preview dos arquivos está sendo renderizado',
    fields: {
      hasPreviewElement: 'Se elemento de preview existe no DOM'
    },
    icon: '🎨'
  },

  'ingest.clips.converting': {
    category: 'FRONTEND',
    description: 'Arquivos de código estão sendo convertidos em clips',
    fields: {
      count: 'Número de arquivos de código sendo processados'
    },
    icon: '🔀'
  },
  
  'ingest.files.complete': {
    category: 'FRONTEND',
    description: 'Ingestão completa - todos os arquivos processados',
    fields: {
      accepted: 'Quantidade final de arquivos aceitos'
    },
    icon: '✅'
  },
  
  'ingest.files.empty': {
    category: 'FRONTEND',
    description: 'Ingestão chamada com lista vazia',
    fields: {},
    icon: '⚠️'
  },
  
  'ingest.codeSnippet': {
    category: 'FRONTEND',
    description: 'Código foi colado/ingerido',
    fields: {
      language: 'Linguagem detectada',
      lines: 'Número de linhas',
      source: 'Origem (paste, file)'
    },
    icon: '💻'
  },
  
  'upload.manager.initialized': {
    category: 'FRONTEND',
    description: 'Gerenciador centralizado de uploads foi inicializado',
    fields: {},
    icon: '🚀'
  },

  'upload.manager.create': {
    category: 'FRONTEND',
    description: 'Nova instância de upload foi criada no gerenciador',
    fields: {
      fileUID: 'ID único do arquivo',
      name: 'Nome do arquivo',
      size: 'Tamanho em bytes'
    },
    icon: '📋'
  },

  'upload.manager.start': {
    category: 'FRONTEND',
    description: 'Upload iniciou no gerenciador',
    fields: {
      fileUID: 'ID único do arquivo'
    },
    icon: '▶️'
  },

  'upload.manager.associatePreview': {
    category: 'FRONTEND',
    description: 'Upload associado a elemento de preview visual',
    fields: {
      fileUID: 'ID único do arquivo'
    },
    icon: '🔗'
  },

  'preview.render.start': {
    category: 'FRONTEND',
    description: 'Renderização de preview de arquivos iniciou',
    fields: {
      fileCount: 'Número de arquivos',
      clipCount: 'Número de clips de código'
    },
    icon: '🎬'
  },

  'preview.items.prepared': {
    category: 'FRONTEND',
    description: 'Itens de preview foram preparados para renderização',
    fields: {
      count: 'Número total de itens'
    },
    icon: '📦'
  },

  'preview.image.processing': {
    category: 'FRONTEND',
    description: 'Imagem está sendo processada para preview',
    fields: {
      name: 'Nome do arquivo',
      size: 'Tamanho em bytes'
    },
    icon: '🖼️'
  },

  'preview.upload.created': {
    category: 'FRONTEND',
    description: 'Upload criado e associado ao preview',
    fields: {
      type: 'Tipo (image, code, doc)',
      uid: 'ID único',
      name: 'Nome do arquivo'
    },
    icon: '✨'
  },

  'preview.associate.complete': {
    category: 'FRONTEND',
    description: 'Associação entre upload e preview completada',
    fields: {
      type: 'Tipo (image, code, doc)',
      uid: 'ID único'
    },
    icon: '✅'
  },

  'preview.upload.starting': {
    category: 'FRONTEND',
    description: 'Upload do arquivo está começando',
    fields: {
      type: 'Tipo (image, code, doc)',
      uid: 'ID único'
    },
    icon: '🚀'
  },
  
  'upload.started': {
    category: 'FRONTEND',
    description: 'Upload iniciado - começando a enviar chunks',
    fields: {
      uploadId: 'ID único do upload',
      name: 'Nome do arquivo sendo enviado',
      totalChunks: 'Total de chunks a enviar'
    },
    icon: '🚀'
  },
  
  'upload.instance.created': {
    category: 'FRONTEND',
    description: 'Instância de upload criada para arquivo',
    fields: {
      name: 'Nome do arquivo',
      size: 'Tamanho em bytes',
      type: 'MIME type do arquivo'
    },
    icon: '🆕'
  },
  
  'upload.part.sent': {
    category: 'FRONTEND',
    description: 'Um chunk foi enviado com sucesso',
    fields: {
      uploadId: 'ID do upload',
      partIndex: 'Índice do chunk (0-based)',
      partId: 'ID retornado pela API',
      progress: 'Percentual de progresso (0-100)'
    },
    icon: '📤'
  },
  
  'upload.progress': {
    category: 'FRONTEND',
    description: 'Atualização de progresso do upload',
    fields: {
      uploadId: 'ID do upload',
      progress: 'Percentual atual (0-100)',
      eta: 'Tempo estimado restante'
    },
    icon: '⏳'
  },
  
  'upload.finished': {
    category: 'FRONTEND',
    description: 'Upload completo - arquivo enviado para OpenAI',
    fields: {
      uploadId: 'ID do upload',
      fileId: 'ID do arquivo na OpenAI',
      totalSize: 'Tamanho total em bytes',
      duration: 'Tempo total em ms'
    },
    icon: '🎉'
  },
  
  'upload.completed': {
    category: 'FRONTEND',
    description: 'Upload finalizado - arquivo pronto para uso',
    fields: {
      uploadId: 'ID do upload',
      fileId: 'ID do arquivo na OpenAI',
      name: 'Nome do arquivo'
    },
    icon: '✨'
  },
  
  'upload.cancelled': {
    category: 'FRONTEND',
    description: 'Upload cancelado durante transmissão (em andamento ou erro)',
    fields: {
      uploadId: 'ID do upload que foi cancelado'
    },
    icon: '⛔',
    color: '#f85149',  // Vermelho - ALARME
    bgColor: '#da3633'
  },
  
  'upload.file.deleted': {
    category: 'FRONTEND',
    description: 'Arquivo completo foi deletado da OpenAI',
    fields: {
      uploadId: 'ID do upload original',
      fileId: 'ID do arquivo que foi deletado'
    },
    icon: '🗑️',
    color: '#3fb950',  // Verde - SUCESSO DE LIMPEZA
    bgColor: '#238636'
  },
  
  'upload.error': {
    category: 'FRONTEND',
    description: 'Erro ocorreu durante upload',
    fields: {
      uploadId: 'ID do upload',
      error: 'Mensagem de erro',
      code: 'Código de erro (se houver)'
    },
    icon: '💥'
  },
  
  // ==================== OPENAI EVENTS ====================
  'openai.upload.create.start': {
    category: 'OPENAI',
    description: 'Iniciando criação de sessão de upload na OpenAI',
    fields: {
      filename: 'Nome do arquivo',
      size_bytes: 'Tamanho em bytes',
      purpose: 'Propósito do upload (user_data, assistants, etc)'
    },
    icon: '🟠'
  },
  
  'openai.upload.create.response': {
    category: 'OPENAI',
    description: 'OpenAI criou sessão de upload com sucesso',
    fields: {
      upload_id: 'ID da sessão',
      expires_at: 'Quando a sessão expira',
      object: 'Tipo do objeto'
    },
    icon: '🟢'
  },
  
  'openai.upload.part.added': {
    category: 'OPENAI',
    description: 'Um chunk foi adicionado ao upload na OpenAI',
    fields: {
      upload_id: 'ID da sessão',
      part_index: 'Índice do chunk',
      part_id: 'ID da parte na OpenAI',
      size_bytes: 'Tamanho do chunk'
    },
    icon: '📦'
  },
  
  'openai.upload.part.response': {
    category: 'OPENAI',
    description: 'OpenAI respondeu confirmando recebimento de chunk',
    fields: {
      upload_id: 'ID da sessão',
      index: 'Índice do chunk',
      part_id: 'ID da parte na OpenAI'
    },
    icon: '📬'
  },

  'openai.upload.complete.response': {
    category: 'OPENAI',
    description: 'OpenAI completou o upload e retornou file_id final',
    fields: {
      upload_id: 'ID da sessão',
      file_id: 'ID final do arquivo'
    },
    icon: '🎉'
  },
  
  'openai.upload.complete': {
    category: 'OPENAI',
    description: 'Upload completado na OpenAI - arquivo pronto',
    fields: {
      upload_id: 'ID da sessão',
      file_id: 'ID final do arquivo',
      total_bytes: 'Total de bytes enviados',
      parts_count: 'Total de parts/chunks'
    },
    icon: '✅'
  },
  
  'openai.file.delete.response': {
    category: 'OPENAI',
    description: 'Arquivo foi deletado com sucesso da OpenAI',
    fields: {
      file_id: 'ID do arquivo deletado',
      deleted: 'Confirmação se foi deletado'
    },
    icon: '🗑️',
    color: '#3fb950',  // Verde - SUCESSO
    bgColor: '#238636'
  },
  
  'openai.upload.cancel.response': {
    category: 'OPENAI',
    description: 'Upload em andamento foi cancelado na OpenAI',
    fields: {
      upload_id: 'ID do upload cancelado'
    },
    icon: '⛔',
    color: '#f85149',  // Vermelho - ALARME
    bgColor: '#da3633'
  },
  
  'openai.upload.cancel.already.cancelled': {
    category: 'OPENAI',
    description: 'Cancel chamado mas upload já estava cancelado (gracioso)',
    fields: {
      upload_id: 'ID do upload'
    },
    icon: '⏭️',
    color: '#8b949e',  // Cinza - INFO
    bgColor: '#3d444d'
  },
  
  'openai.error.upload': {
    category: 'OPENAI',
    description: 'Erro durante operação de upload na OpenAI',
    fields: {
      error: 'Mensagem de erro',
      code: 'Código de erro da API',
      upload_id: 'ID do upload afetado'
    },
    icon: '⚠️'
  },
  
  'openai.error.delete': {
    category: 'OPENAI',
    description: 'Erro ao deletar arquivo na OpenAI',
    fields: {
      error: 'Mensagem de erro',
      file_id: 'ID do arquivo'
    },
    icon: '⚠️'
  },
  
  'openai.error.cancel': {
    category: 'OPENAI',
    description: 'Erro ao cancelar upload na OpenAI',
    fields: {
      error: 'Mensagem de erro',
      upload_id: 'ID do upload'
    },
    icon: '⚠️'
  },
  
  // ==================== BACKEND EVENTS ====================
  'backend.telemetry.received': {
    category: 'BACKEND',
    description: 'Backend recebeu evento de telemetria do frontend',
    fields: {
      event: 'Nome do evento recebido',
      client_timestamp: 'Timestamp do cliente',
      server_received_at: 'Timestamp do servidor'
    },
    icon: '📨'
  },
  
  'backend.upload.initiated': {
    category: 'BACKEND',
    description: 'Backend iniciou processamento de upload',
    fields: {
      upload_id: 'ID do upload',
      file_id: 'ID do arquivo'
    },
    icon: '🔧'
  },
  
  'backend.upload.completed': {
    category: 'BACKEND',
    description: 'Backend completou processamento de upload',
    fields: {
      upload_id: 'ID do upload',
      file_id: 'ID do arquivo'
    },
    icon: '✅'
  }
};

export function getEventInfo(eventName) {
  return EVENT_CATALOG[eventName] || {
    category: 'UNKNOWN',
    description: 'Evento não catalogado',
    fields: {},
    icon: '❓'
  };
}

export function formatPayload(payload) {
  if (!payload || Object.keys(payload).length === 0) {
    return 'Sem dados';
  }
  
  return Object.entries(payload)
    .map(([key, value]) => {
      if (value === null || value === undefined) return null;
      
      // Truncar strings longas
      let displayValue = value;
      if (typeof value === 'string' && value.length > 50) {
        displayValue = value.slice(0, 47) + '...';
      } else if (typeof value === 'number') {
        // Formatar números grandes - usar utilitário centralizado
        displayValue = formatBytes(value);
      }
      
      return `${key}: ${displayValue}`;
    })
    .filter(Boolean)
    .join(' | ');
}
