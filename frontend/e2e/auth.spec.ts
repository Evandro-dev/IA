import { test, expect, type Page } from '@playwright/test';

const options = {
  registration_mode: 'public',
  recovery_enabled: true,
  version: 'local',
  providers: [],
  documents: { terms: 'Termos de teste', privacy: 'Aviso de teste' },
};
async function guest(page: Page) {
  const writes: string[] = [];
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.route('**/api/v1/**', (r) => {
    const path = new URL(r.request().url()).pathname.slice(7);
    if (r.request().method() === 'POST') writes.push(path);
    if (path === '/auth/options') return r.fulfill({ json: options });
    if (
      path === '/auth/registration/start' ||
      path === '/auth/verification/resend' ||
      path === '/auth/password/forgot'
    )
      return r.fulfill({ status: 202, json: { message: 'Confira sua caixa de entrada.' } });
    return r.fulfill({ status: 401, json: { message: 'Credenciais inválidas.' } });
  });
  return writes;
}

test('continuação neutra, correção e erro sem consultar a existência da conta', async ({
  page,
}) => {
  const writes = await guest(page);
  await page.goto('/login');
  const id = page.locator('input[name=username]');
  await expect(id).toBeFocused();
  await id.fill('pessoa@example.org');
  await id.press('Enter');
  const pw = page.locator('input[name=password]');
  await expect(pw).toBeFocused();
  await page.getByRole('button', { name: /Alterar e-mail/ }).click();
  await expect(id).toBeFocused();
  await id.fill('outra_pessoa');
  await id.press('Enter');
  await expect(pw).toBeFocused();
  expect(writes).toEqual([]);
  await pw.fill('credencial de teste');
  await pw.press('Enter');
  await expect(page.getByRole('alert')).toHaveText('Credenciais inválidas.');
  expect(writes).toEqual(['/auth/login']);
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toHaveCount(0);
});

test('carrossel manual, teclado, janela curta e seis larguras', async ({ page }) => {
  await guest(page);
  await page.goto('/login');
  const dialog = page.getByRole('dialog');
  await expect(dialog).toBeVisible();
  const carousel = page.getByRole('region', { name: 'Recursos do Orion' });
  for (const width of [320, 360, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 720 });
    if (width >= 1024) await expect(carousel).toBeVisible();
    else await expect(carousel).toBeHidden();
    expect(await dialog.evaluate((node) => node.scrollWidth <= node.clientWidth)).toBe(true);
  }
  await expect(
    carousel.getByRole('button', { name: /Recurso anterior|Próximo recurso/ }),
  ).toHaveCount(0);
  const first = carousel.getByRole('button', { name: 'Mostrar Projetos' });
  await expect(first).toHaveAttribute('aria-current', 'true');
  await first.focus();
  for (const name of ['Biblioteca', 'Pesquisa', 'Tarefas', 'Projetos']) {
    await page.keyboard.press('ArrowRight');
    const item = carousel.getByRole('button', { name: 'Mostrar ' + name });
    await expect(item).toHaveAttribute('aria-current', 'true');
    await expect(item).toBeFocused();
    await expect(carousel.locator('.showcase-card')).toHaveCount(6);
  }
  await page.keyboard.press('ArrowLeft');
  await expect(carousel.getByText(/Acompanhe suas tarefas/)).toBeVisible();
  await first.click();
  await expect
    .poll(() =>
      carousel
        .locator('img')
        .evaluateAll(
          (nodes) =>
            nodes.filter((node) => node instanceof HTMLImageElement && node.naturalWidth === 480)
              .length,
        ),
    )
    .toBe(6);
  await page.setViewportSize({ width: 1080, height: 400 });
  await expect(carousel).toBeHidden();
  await page.getByRole('link', { name: 'Criar conta' }).click();
  await page.getByRole('link', { name: 'Voltar para entrar' }).click();
  await expect(page.locator('input[name=username]')).toBeFocused();
});

test('cadastro exige os aceites e aplica a espera para reenvio', async ({ page }) => {
  await page.clock.install();
  const requests = await guest(page);
  await page.goto('/register');
  await page.getByLabel('Nome completo').fill('Pessoa de Teste');
  await page.getByLabel('E-mail', { exact: true }).fill('teste@example.org');
  await page.locator('input[name=password]').fill('uma senha de teste local');
  const submit = page.getByRole('button', { name: 'Criar conta' });
  await submit.click();
  expect(requests).toEqual([]);
  await page.getByLabel(/Aceito os termos/).check();
  await page.getByLabel(/Li o aviso/).check();
  await submit.click();
  const resend = page.getByRole('button', { name: /Reenviar/ });
  await expect(resend).toBeDisabled();
  await expect(page.locator('input[name=password]')).toHaveCount(0);
  await page.clock.fastForward(62000);
  await expect(resend).toBeEnabled();
  await resend.click();
  await expect(resend).toBeDisabled();
  expect(requests).toEqual(['/auth/registration/start', '/auth/verification/resend']);
});

test('falha de configuração oferece nova tentativa e cadastro fechado não mostra formulário', async ({
  page,
}) => {
  await guest(page);
  let broken = true;
  await page.route('**/api/v1/auth/options', (r) =>
    broken
      ? r.fulfill({ status: 503, json: {} })
      : r.fulfill({ json: { ...options, registration_mode: 'closed', documents: null } }),
  );
  await page.goto('/register');
  await expect(page.getByRole('alert')).toBeVisible();
  broken = false;
  await page.getByRole('button', { name: 'Tentar novamente' }).click();
  await expect(page.getByText('Cadastro fechado nesta instalação.')).toBeVisible();
  await expect(page.locator('input[name=password]')).toHaveCount(0);
});

test('cadastro social exibe termos e recusa origem inválida', async ({ page }) => {
  await guest(page);
  await page.route('**/auth/options', (r) =>
    r.fulfill({ json: { ...options, providers: ['github', 'google', 'microsoft'] } }),
  );
  await page.route('**/auth/oauth/github/start', (r) =>
    r.fulfill({ json: { url: 'https://github.com.example.invalid/authorize' } }),
  );
  await page.goto('/register');
  await page.getByRole('button', { name: 'Criar conta com GitHub' }).click();
  await expect(page.getByRole('alert')).toBeVisible();
  await expect(page).toHaveURL(/\/register$/);
  await expect(page.getByText(/Ao continuar com um provedor/)).toBeVisible();
});

test('falha no retorno do provedor permite recomeçar sem enviar credenciais', async ({ page }) => {
  const writes = await guest(page);
  await page.goto('/login?oauth=return#provider-error');
  await expect(page.getByRole('alert')).toContainText('validar o retorno do provedor');
  await page.getByRole('button', { name: 'Voltar para entrar' }).click();
  await expect(page.locator('input[name=username]')).toBeVisible();
  await expect(page).toHaveURL(/\/login$/);
  expect(writes).toEqual([]);
});

test('retorno recusado oferece recomeço, sem repetir a autorização', async ({ page }) => {
  const writes = await guest(page);
  await page.goto('/login#provider-login');
  await expect(page.getByRole('alert')).toBeVisible();
  await page.getByRole('button', { name: 'Voltar para entrar' }).click();
  await expect(page.locator('input[name=username]')).toBeVisible();
  expect(writes).toEqual(['/auth/oidc/complete']);
});

test('rotação da galeria, pausa e retomada sem perder o formulário', async ({ page }) => {
  await guest(page);
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.setViewportSize({ width: 1280, height: 820 });
  await page.goto('/login');
  const field = page.locator('input[name=username]');
  await field.fill('nome_de_teste');
  const box = page.getByRole('region', { name: 'Recursos do Orion' });
  const current = box.locator('[aria-current=true]');
  await expect(current).toHaveAccessibleName('Mostrar Projetos');
  await expect(current).toHaveAccessibleName('Mostrar Biblioteca', { timeout: 8500 });
  await expect(field).toBeFocused();
  await box.getByRole('button', { name: 'Pausar slides' }).click();
  await expect(box.locator('.orion-progress')).toHaveCSS('animation-play-state', 'paused');
  await box.getByRole('button', { name: 'Mostrar Pesquisa' }).click();
  await expect(box.locator('svg[viewBox="0 0 120 60"]')).toHaveCount(6);
  await box.getByRole('button', { name: 'Retomar slides' }).click();
  await expect(box.locator('.orion-progress')).toHaveCSS('animation-play-state', 'running');
  await expect(field).toHaveValue('nome_de_teste');
  await page.getByRole('link', { name: 'Criar conta' }).click();
  await expect(page.getByRole('button', { name: 'Criar conta', exact: true })).toBeVisible();
  await expect(box.locator('button[aria-label^="Mostrar "]')).toHaveCount(4);
});

test('ajuda local para configurar os três provedores sem fabricar login', async ({ page }) => {
  const writes = await guest(page);
  await page.route('**/auth/options', (r) =>
    r.fulfill({ json: { ...options, provider_setup: true } }),
  );
  await page.goto('/login');
  for (const name of ['Google', 'Microsoft', 'GitHub']) {
    await page.getByRole('button', { name: 'Configurar ' + name }).click();
    const info = page.locator('#provider-setup');
    await expect(info).toContainText(
      'https://localhost:8443/api/v1/auth/' +
        (name === 'GitHub' ? 'oauth' : 'oidc') +
        '/' +
        name.toLowerCase() +
        '/callback',
    );
    await expect(info.getByRole('link')).toHaveAttribute('rel', 'noopener noreferrer');
    await expect(info.locator('input')).toHaveCount(0);
  }
  expect(writes).toEqual([]);
  await page.getByRole('link', { name: 'Criar conta' }).click();
  await page.getByRole('button', { name: 'Configurar Microsoft' }).click();
  await expect(page.locator('#provider-setup')).toContainText('contas pessoais');
  await expect(page.locator('input[name=password]')).toHaveCount(1);
  expect(writes).toEqual([]);
});
