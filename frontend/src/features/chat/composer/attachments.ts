const maxFiles = 10;

export function attachmentError(files: File[], reused: number, limitMB: number) {
  if (files.some((file) => file.name.startsWith('.') || file.name.toLowerCase().endsWith('.env')))
    return 'Arquivos ocultos e de ambiente não podem ser anexados.';
  if (files.length + reused > maxFiles) return 'Limite de anexos excedido. Use até 10 arquivos.';
  if (files.reduce((sum, file) => sum + file.size, 0) > limitMB * 1024 ** 2)
    return 'Limite de anexos excedido. Use até ' + limitMB + ' MiB por mensagem.';
  return '';
}
