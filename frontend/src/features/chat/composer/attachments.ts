type StoredFile = { name: string; size: number; mime?: string };
const maxFiles = 10;

export function attachmentError(
  files: readonly File[],
  reused: readonly StoredFile[],
  limitMB: number,
  documentLimit?: number | null,
) {
  if (files.some((file) => file.name.startsWith('.') || file.name.toLowerCase().endsWith('.env')))
    return 'Arquivos ocultos e de ambiente não podem ser anexados.';
  if (files.length + reused.length > maxFiles)
    return 'Limite de anexos excedido. Use até 10 arquivos.';
  const all = [...files, ...reused];
  if (all.some((file) => !Number.isSafeInteger(file.size) || file.size < 0))
    return 'Não foi possível confirmar o tamanho de um anexo. Atualize a biblioteca.';
  if (all.reduce((sum, file) => sum + file.size, 0) > limitMB * 1024 ** 2)
    return 'Limite de anexos excedido. Use até ' + limitMB + ' MiB por mensagem.';
  if (documentLimit) {
    const documents = all.filter((file) => {
      const mime = 'type' in file ? file.type : file.mime;
      return !(mime?.startsWith('image/') || (!mime && /\.(gif|webp|png|jpe?g)$/i.test(file.name)));
    });
    if (
      documents.some((file) => file.size >= documentLimit) ||
      documents.reduce((sum, file) => sum + file.size, 0) > documentLimit
    ) {
      const mb = documentLimit / 1_000_000;
      return 'Use menos de ' + mb + ' MB por documento e até ' + mb + ' MB no total.';
    }
  }
  return '';
}
