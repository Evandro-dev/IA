import { chromium } from 'playwright';
const { LOCAL_TEST_USER, LOCAL_TEST_PASS } = process.env;
if (!LOCAL_TEST_USER || !LOCAL_TEST_PASS) throw new Error('Use python -m tests.browser');
const browser = await chromium.launch();
try {
  const context = await browser.newContext();
  const page = await context.newPage();
  const origin = 'http://127.0.0.1:48080';
  page.setDefaultTimeout(12000);
  await page.route('**/*', (r) =>
    new URL(r.request().url()).origin === origin ? r.continue() : r.abort(),
  );
  await page.goto(origin);
  await page.getByRole('button', { name: 'Entrar' }).click();
  await page.locator('input[name=username]').fill(LOCAL_TEST_USER);
  await page.getByRole('button', { name: 'Continuar', exact: true }).click();
  await page.locator('input[type=password]').fill(LOCAL_TEST_PASS);
  await page.getByRole('button', { name: 'Acessar espaço de trabalho' }).click();
  await page.getByText(/Mock local/).waitFor();
  if (!(await page.getByRole('button', { name: 'Ditar com voz' }).isDisabled()))
    throw Error('Serviço de voz externo disponível com mock');
  const profile = () => page.getByRole('button', { name: /Perfil de/ }).click();
  const send = async (text: string) => {
    await page.locator('#user-input').fill(text);
    await page.getByRole('button', { name: 'Enviar mensagem' }).click();
  };
  await page.getByRole('button', { name: 'Memória', exact: true }).click();
  await page.getByLabel('Chave', { exact: true }).fill('idioma');
  await page.getByLabel('Conteúdo da memória').fill('Português brasileiro');
  await page.getByRole('button', { name: 'Salvar memória' }).click();
  await page.getByText('Português brasileiro', { exact: true }).waitFor();
  await page.keyboard.press('Escape');
  await page.locator('#file-input').setInputFiles({
    name: 'nota.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from('Minha anotação'),
  });
  await send('Qual idioma?');
  await page.waitForURL(/\/c\/[0-9a-f-]{36}$/);
  const url = page.url();
  await page
    .locator('article')
    .getByText(/idioma: Português brasileiro/)
    .waitFor();
  await page.reload();
  await page.getByText(/idioma: Português brasileiro/).waitFor();
  await page.getByRole('button', { name: 'Visualizar nota.txt' }).click();
  await page.getByText('Minha anotação', { exact: true }).waitFor();
  await page.keyboard.press('Escape');
  await page.locator('#user-input').fill('rascunho');
  await page.getByRole('button', { name: 'Novo chat' }).click();
  await page.waitForURL(origin + '/');
  await page.goBack();
  await page.getByText(/idioma: Português brasileiro/).waitFor();
  if ((await page.locator('#user-input').inputValue()) !== 'rascunho')
    throw Error('Falha no rascunho');
  await page.goForward();
  await page.keyboard.press('Control+k');
  await page.getByRole('combobox', { name: 'Pesquisar conversas' }).fill('idioma');
  await page.getByRole('option', { name: /Qual idioma/ }).click();
  await page.waitForURL(url);
  await page.getByText(/idioma: Português brasileiro/).waitFor();
  await send('/lento');
  await page.getByRole('button', { name: 'Interromper' }).waitFor();
  await page.getByText('Processando simulação local…').waitFor();
  await profile();
  await page.getByRole('menuitem', { name: 'Configurações' }).click();
  await page.getByText('Resposta em andamento').waitFor();
  await page.getByRole('link', { name: 'Voltar ao chat' }).click();
  await page.getByRole('button', { name: 'Interromper' }).waitFor();
  await page.getByRole('button', { name: 'Novo chat' }).click();
  await page.getByRole('button', { name: 'Interromper e abrir' }).click();
  await page.waitForURL(origin + '/');
  await send('/artefato');
  await page.getByRole('button', { name: 'Visualizar exemplo.md' }).click();
  await page.getByText(/Artefato de teste/).waitFor();
  await page.keyboard.press('Escape');
  await page.goto(url);
  await page.getByText(/Resposta interrompida/).waitFor();
  if (await page.getByText('exemplo.md').count()) throw Error('Mistura de históricos');
  const second = await page.context().newPage();
  await second.route('**/*', (r) =>
    new URL(r.request().url()).origin === origin ? r.continue() : r.abort(),
  );
  await second.goto(url);
  await second.getByText(/Resposta interrompida/).waitFor();
  await second.getByRole('link', { name: 'Qual idioma?' }).hover();
  await second.getByRole('button', { name: 'Opções de Qual idioma?' }).click();
  // Hold a pending upload at the browser boundary while another tab removes this chat.
  let release: () => void = () => {};
  const hold = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route('**/api/v1/files', async (r) => {
    await hold;
    await r.abort();
  });
  await page.locator('#file-input').setInputFiles({
    name: 'pendente.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from('Pendente'),
  });
  const uploading = page.waitForRequest('**/api/v1/files');
  await send('Não deve ser aceito');
  await uploading;
  await second.getByRole('menuitem', { name: 'Excluir conversa' }).click();
  await second.getByRole('button', { name: 'Confirmar exclusão' }).click();
  await second.waitForURL(origin + '/');
  await page.waitForURL(origin + '/');
  release();
  await second.close();
  if (await page.getByText('pendente.txt').count()) throw Error('Anexo residual');
  await page.goto(url);
  await page.getByRole('button', { name: 'Iniciar novo chat' }).click();
  await page.goto(origin + '/c/invalido');
  await page.getByText('Link de conversa inválido.').waitFor();
  await page.getByRole('button', { name: 'Iniciar novo chat' }).click();
  console.log(
    'Memória, anexo, mock, rota, histórico, rascunho, cancelamento, artefato e exclusão passaram.',
  );
  await page.getByRole('button', { name: 'Recolher barra lateral' }).click();
  await page.getByRole('button', { name: 'Expandir barra lateral' }).waitFor();
  await page.getByRole('button', { name: 'Tarefas', exact: true }).click();
  await page.getByRole('button', { name: 'Avaliar classificador' }).click();
  await page.getByRole('button', { name: 'Aprovar' }).click();
  await page.getByText(/Conclu/).waitFor();
  await page.locator('summary').click();
  await page.getByText(/accuracy/).waitFor();
  await profile();
  await page.getByRole('menuitem', { name: 'Sair' }).click();
  await page.getByRole('button', { name: 'Entrar' }).waitFor();
  console.log('Login, sessão, aprovação, fila, resultado e logout passaram.');
} finally {
  await browser.close();
}
