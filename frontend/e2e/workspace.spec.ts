import { test, expect } from '@playwright/test';
const id = '12345678-1234-4123-b123-123456789012';
test('rascunho, tema e navegação por teclado', async ({ page }) => {
  await page.route('**/api/v1/**', (route) => route.fulfill({ status: 401, json: {} }));
  await page.goto('/');
  await expect(page.locator('#main-title')).toBeVisible();
  await page.locator('#user-input').fill('Teste');
  await page.getByRole('button', { name: 'Enviar mensagem' }).click();
  await expect(page.getByRole('dialog')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.locator('#user-input')).toHaveValue('Teste');
  await page.emulateMedia({ colorScheme: 'dark' });
  await expect(page.locator('main')).toHaveCSS('background-color', 'rgb(20, 20, 20)');
});
test('anexo, resposta SSE, Markdown seguro e fontes', async ({ page }) => {
  await page.route('**/api/v1/**', async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith('auth/session'))
      return route.fulfill({ json: { id, username: 'local', csrf: 'mock', admin: false } });
    if (path.endsWith('settings')) return route.fulfill({ json: { mode: 'auto' } });
    if (path.endsWith('capabilities'))
      return route.fulfill({
        json: {
          enabled: true,
          provider: 'mock',
          web: true,
          code: false,
          image: false,
          file_search: false,
          max_mb: 64,
          models: { auto: 'test', fast: 'test', thinking: 'test' },
        },
      });
    if (path.endsWith('/projects')) return route.fulfill({ json: [] });
    if (path.endsWith('/conversations'))
      return route.fulfill({
        json: [{ title: 'Teste', id, archived: false, pinned: false, project_id: null }],
      });
    if (path.endsWith('/content')) return route.fulfill({ body: 'Arquivo recuperado' });
    if (path.endsWith('/files')) return route.fulfill({ json: { id, name: 'teste.txt' } });
    if (path.endsWith('/responses')) {
      expect(route.request().method()).toBe('POST');
      expect(route.request().headers()['x-csrf-token']).toBe('mock');
      expect(route.request().postDataJSON()).toMatchObject({
        text: 'Olá',
        attachments: [id],
        web: true,
      });
      return route.fulfill({
        contentType: 'text/event-stream',
        body:
          'event: ready\ndata: ' +
          JSON.stringify({
            id,
            provider: 'mock',
            model: 'mock',
            conversation_id: id,
            title: 'Teste',
          }) +
          '\n\nevent: delta\ndata: ' +
          JSON.stringify({
            text: '**Olá mundo** <img src=x onerror=alert(1)> [teste](javascript:alert(1))',
          }) +
          '\n\nevent: completed\ndata: ' +
          JSON.stringify({ sources: [{ label: 'Referência', url: 'https://example.org' }] }) +
          '\n\n',
      });
    }
    return route.abort();
  });
  await page.goto('/');
  await expect(page.getByText('Minha conta', { exact: true })).toBeVisible();
  await expect(page.getByText('local', { exact: true })).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Ditar com voz' })).toBeDisabled();
  await page.getByRole('button', { name: 'Mais opções' }).click();
  await expect(page.getByRole('button', { name: 'Criar imagem' })).toBeDisabled();
  await page.getByRole('button', { name: 'Buscar na web' }).click();
  await expect(page.getByRole('button', { name: 'Mais opções' })).toBeFocused();
  await page
    .locator('#file-input')
    .setInputFiles({ name: 'teste.txt', mimeType: 'text/plain', buffer: Buffer.from('demo') });
  await page.locator('#user-input').fill('Olá');
  await page.getByRole('button', { name: 'Enviar mensagem' }).click();
  await expect(page.locator('strong')).toHaveText('Olá mundo');
  await page.evaluate(() => Object.defineProperty(navigator, 'clipboard', { value: undefined }));
  await page.getByRole('button', { name: 'Copiar resposta' }).click();
  await expect(page.getByText(/Não foi possível copiar/)).toBeVisible();
  await expect(page.locator('article img, a[href^="javascript:"]')).toHaveCount(0);
  await page.getByRole('button', { name: 'Visualizar teste.txt' }).click();
  await expect(page.getByRole('dialog')).toContainText('Arquivo recuperado');
  await page.keyboard.press('Escape');
  await page.getByText('Fontes (1)').click();
  await expect(page.getByRole('link', { name: 'Referência' })).toHaveAttribute(
    'href',
    'https://example.org/',
  );
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
  ).toBeTruthy();
});

test('prévia local, navegação e remoção sem transmitir arquivos', async ({ page }) => {
  await page.route('**/api/v1/**', (route) => route.fulfill({ status: 401, json: {} }));
  await page.goto('/');
  await page.locator('#file-input').setInputFiles(
    ['um', 'dois'].map((name) => ({
      name: name + '.txt',
      mimeType: 'text/plain',
      buffer: Buffer.from('Arquivo ' + name),
    })),
  );
  await page.getByRole('button', { name: 'um.txt', exact: true }).click();
  await expect(page.getByRole('dialog')).toContainText('Arquivo um');
  await page.keyboard.press('ArrowRight');
  await expect(page.getByRole('dialog')).toContainText('Arquivo dois');
  await page.getByRole('button', { name: 'Arquivo anterior' }).click();
  await expect(page.getByRole('dialog')).toContainText('Arquivo um');
  await page.keyboard.press('Escape');
  await page.getByRole('button', { name: 'Remover um.txt' }).click();
  await expect(page.getByRole('button', { name: 'um.txt', exact: true })).toHaveCount(0);
});

test('código colado volta ao compositor e anexos rejeitados preservam o texto', async ({
  page,
}) => {
  await page.route('**/api/v1/**', (r) => r.fulfill({ status: 401, json: {} }));
  await page.goto('/');
  const input = page.locator('#user-input');
  await input.fill('Antes ');
  const code = 'const mensagem = "' + 'ação'.repeat(25) + '";';
  async function paste(value: string) {
    await input.evaluate((element, raw) => {
      const dt = new DataTransfer();
      dt.setData('text/plain', raw);
      element.dispatchEvent(
        new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true }),
      );
    }, value);
  }
  await paste(code);
  await page.getByRole('button', { name: 'Voltar ao texto' }).click();
  await expect(input).toHaveValue('Antes ' + code);
  await page.locator('#file-input').setInputFiles(
    Array.from({ length: 10 }, (_, i) => ({
      name: i + '.txt',
      mimeType: 'text/plain',
      buffer: Buffer.from('x'),
    })),
  );
  await paste('a'.repeat(24001));
  expect(await input.inputValue()).toHaveLength(6 + code.length + 24001);
  await expect(page.getByRole('alert')).toContainText('rascunho');
});
test('PDF isolado em canvas e texto HTML inerte', async ({ page }) => {
  await page.route('**/api/v1/**', (r) => r.fulfill({ status: 401, json: {} }));
  await page.goto('/');
  const other = await page.context().newPage();
  await other.setContent('<p>Prévia de prova</p>');
  const pdf = await other.pdf();
  await other.close();
  await page.locator('#file-input').setInputFiles([
    { name: 'pagina.pdf', mimeType: 'application/pdf', buffer: pdf },
    {
      name: 'perigo.html',
      mimeType: 'text/html',
      buffer: Buffer.from('<img src=x onerror="alert(0)">'),
    },
  ]);
  await page.getByRole('button', { name: 'pagina.pdf', exact: true }).click();
  await expect(page.getByLabel('Páginas do PDF')).toContainText('1 / 1', { timeout: 12000 });
  await page.getByLabel('Zoom do PDF').selectOption('1.5');
  await page.getByRole('button', { name: 'Próximo arquivo' }).click();
  await expect(page.getByRole('dialog')).toContainText('onerror');
  await expect(page.locator('dialog img')).toHaveCount(0);
});
