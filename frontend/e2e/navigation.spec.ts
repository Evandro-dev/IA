import { test, expect, type Page } from '@playwright/test';
const owner = '44000000-1234-4123-b123-123456789012';
const id = (n: number) => '55000000-1234-4123-b123-' + String(n).padStart(12, '0');
const chats = Array.from({ length: 49 }, (_, i) => ({
  id: id(i),
  title: 'Conversa ' + i,
  pinned: i < 24,
  archived: false,
  project_id: null,
}));
const projects = Array.from({ length: 101 }, (_, i) => ({ id: id(i + 100), title: 'Pasta ' + i }));
async function local(page: Page) {
  await page.route('**/api/v1/**', (r) => {
    const url = new URL(r.request().url());
    const path = url.pathname.slice(7);
    const send = (json: unknown) => r.fulfill({ json });
    if (path === '/auth/session')
      return send({
        id: owner,
        username: 'login',
        display_name: 'Teste',
        admin: false,
        csrf: 'test',
      });
    if (path === '/settings') return send({ mode: 'auto' });
    if (path === '/projects')
      return send(projects.slice(Number(url.searchParams.get('offset'))).slice(0, 100));
    if (path === '/tasks') return send([]);
    if (path === '/conversations') {
      const cursor = url.searchParams.get('cursor');
      const start = cursor ? chats.findIndex((c) => c.id === cursor) + 1 : 0;
      return send(
        chats
          .filter((c) => c.title.includes(url.searchParams.get('q') ?? ''))
          .slice(start, start + 24),
      );
    }
    if (path.endsWith('/messages')) return send([]);
    if (path.startsWith('/conversations/')) return send(chats.find((c) => c.id === path.slice(15)));
    if (path === '/capabilities')
      return send({
        enabled: true,
        provider: 'mock',
        web: false,
        code: false,
        image: false,
        file_search: false,
        max_mb: 64,
        models: { auto: 'mock', fast: 'mock', thinking: 'mock' },
      });
    return r.fulfill({ status: 404, json: { message: 'Ausente' } });
  });
  await page.goto('/');
  await expect(page.getByText(/Mock local/)).toBeVisible();
}
async function drawer(page: Page) {
  const mobile = page.getByRole('button', { name: 'Conversas e tarefas' });
  if (await mobile.isVisible()) await mobile.click();
}
test('paginação global, menus, links e retorno de foco', async ({ page }) => {
  await local(page);
  await drawer(page);
  await page.getByRole('button', { name: 'Ver mais projetos' }).click();
  await expect(page.getByRole('link', { name: 'Pasta 100' })).toBeAttached();
  await expect(page.getByRole('link', { name: 'Conversa 24' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Ver mais conversas' }).click();
  await expect(page.getByRole('link', { name: 'Conversa 24' })).toHaveCount(1);
  const trigger = page.getByRole('button', { name: 'Opções de Conversa 24', exact: true });
  await trigger.focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('menuitem', { name: 'Renomear' })).toBeVisible();
  await page.getByRole('menuitem', { name: 'Mover para projeto' }).focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.getByRole('menuitem', { name: 'Sem projeto' })).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('menuitem', { name: 'Mover para projeto' })).toBeFocused();
  await expect(page.getByRole('menuitem', { name: 'Sem projeto' })).toHaveCount(0);
  await page.keyboard.press('Escape');
  await expect(trigger).toBeFocused();
  await page.getByRole('link', { name: 'Conversa 24' }).click();
  await expect(page).toHaveURL('/c/' + id(24));
  await expect(page.getByRole('dialog')).toHaveCount(0);
});
test('pesquisa com teclado, preferência visual e rascunho', async ({ page }) => {
  await local(page);
  await page.locator('#user-input').fill('não perder');
  await page.keyboard.press('Control+k');
  const input = page.getByRole('combobox', { name: 'Pesquisar conversas' });
  await expect(input).toBeFocused();
  await input.fill('nada');
  await expect(page.getByText('Nenhuma conversa encontrada.')).toBeVisible();
  await page.keyboard.press('Escape');
  await drawer(page);
  await page.getByRole('button', { name: 'Perfil de Teste' }).click();
  await page.getByRole('menuitem', { name: 'Configurações' }).click();
  await page.getByLabel('Aparência').selectOption('dark');
  await page.getByRole('link', { name: 'Voltar ao chat' }).click();
  await expect(page.locator('#user-input')).toHaveValue('não perder');
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  expect(await page.evaluate(() => JSON.stringify(localStorage))).not.toContain('não perder');
});
test('rascunhos isolados por projeto e retorno para tarefas globais', async ({ page }) => {
  await local(page);
  const input = page.locator('#user-input');
  await input.fill('geral');
  await drawer(page);
  await page.getByRole('link', { name: 'Pasta 0', exact: true }).click();
  await page.getByRole('button', { name: 'Novo chat aqui' }).click();
  await expect(input).toHaveValue('');
  await input.fill('do projeto');
  await drawer(page);
  await page.getByRole('button', { name: 'Tarefas', exact: true }).click();
  const selector = page.getByLabel('Projeto das tarefas');
  await expect(selector).toHaveValue(id(100));
  await selector.selectOption('');
  await expect(selector).toHaveValue('');
  await page.getByRole('link', { name: 'Voltar ao chat' }).click();
  await expect(input).toHaveValue('do projeto');
  await drawer(page);
  await page.getByRole('button', { name: 'Novo chat', exact: true }).last().click();
  await expect(input).toHaveValue('geral');
});
test('conflito de memória preserva texto até decisão explícita', async ({ page }) => {
  await local(page);
  let changed = false;
  const row = { key: 'idioma', version: 1, origin: 'manual', updated_at: '2026-12-26', text: 'pt' };
  await page.route('**/api/v1/memory/**', (r) => {
    if (r.request().method() === 'GET')
      return r.fulfill({ json: [changed ? { ...row, version: 2, text: 'pt-BR' } : row] });
    changed = true;
    return r.fulfill({ status: 409, json: { message: 'Conflito' } });
  });
  await page.getByRole('button', { name: 'Memória', exact: true }).click();
  await page.getByRole('button', { name: 'Editar', exact: true }).click();
  const area = page.getByLabel('Conteúdo da memória');
  await area.fill('francês');
  await page.getByRole('button', { name: 'Atualizar memória' }).click();
  await expect(page.getByRole('status').filter({ hasText: 'pt-BR' })).toBeVisible();
  await expect(area).toHaveValue('francês');
  await expect(page.getByRole('button', { name: 'Atualizar memória' })).toBeDisabled();
  await page.getByRole('button', { name: /Editar a partir/ }).click();
  await expect(area).toHaveValue('francês');
  await expect(page.getByRole('button', { name: 'Atualizar memória' })).toBeEnabled();
});
test('320 a 1440 px sem rolagem horizontal', async ({ page }) => {
  await local(page);
  for (const width of [320, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 640 });
    if (width < 768) {
      await page.getByRole('button', { name: 'Conversas e tarefas' }).click();
      await expect(page.getByRole('dialog')).toBeVisible();
      expect(
        await page.locator('dialog').evaluate((el) => el.scrollWidth <= el.clientWidth),
      ).toBeTruthy();
      await page.keyboard.press('Escape');
    } else {
      await expect(page.locator('aside')).toHaveCSS('width', width < 1024 ? '56px' : '280px', {
        timeout: 3000,
      });
    }
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
    ).toBeTruthy();
  }
  await page.getByRole('button', { name: 'Recolher barra lateral' }).click();
  await expect(page.locator('aside')).toHaveCSS('width', '56px');
  await page.reload();
  await expect(page.locator('aside')).toHaveCSS('width', '56px');
});

test('perfil em conflito, modo sincronizado e sessões privadas', async ({ page }) => {
  await local(page);
  let profile = {
    full_name: 'Pessoa de teste',
    display_name: 'Teste',
    email: null,
    verified: false,
    status: 'active',
    time_zone: 'UTC',
    version: 1,
  };
  let writes = 0;
  let mode = 'auto';
  await page.route('**/api/v1/settings', (r) => {
    if (r.request().method() === 'PUT') {
      const data: unknown = r.request().postDataJSON();
      if (data && typeof data === 'object' && 'mode' in data && typeof data.mode === 'string')
        mode = data.mode;
    }
    return r.fulfill({ json: { mode } });
  });
  await page.route('**/api/v1/me', (r) => {
    if (r.request().method() === 'PATCH') {
      writes++;
      profile = { ...profile, full_name: 'Nome da outra aba', version: 2 };
      if (writes === 1) return r.fulfill({ status: 409, json: { message: 'Edição concorrente' } });
      expect(r.request().postDataJSON()).toMatchObject({ version: 2, full_name: 'Minha edição' });
      profile = { ...profile, full_name: 'Minha edição', version: 3 };
    }
    return r.fulfill({ json: profile });
  });
  await page.route('**/api/v1/auth/options', (r) =>
    r.fulfill({
      json: {
        version: '1',
        providers: [],
        documents: null,
        recovery_enabled: false,
        registration_mode: 'closed',
      },
    }),
  );
  await page.route('**/api/v1/me/identities', (r) => r.fulfill({ json: [] }));
  const device = {
    id: id(800),
    method: 'password',
    current: true,
    client: 'Chrome',
    created_at: '2026-12-27T08:00:00Z',
    expires_at: '2026-12-27T20:00:00Z',
    last_seen_at: '2026-12-27T08:15:00Z',
    idle_expires_at: '2026-12-27T09:15:00Z',
  };
  await page.route('**/api/v1/me/sessions', (r) =>
    r.fulfill({ json: [device, { ...device, id: id(801), current: false, client: 'Firefox' }] }),
  );
  await page.goto('/settings');
  const pref = page.getByLabel('Modo de resposta padrão');
  await expect(pref).toBeEnabled();
  await pref.selectOption('thinking');
  await expect.poll(() => mode).toBe('thinking');
  await page.getByRole('link', { name: 'Voltar ao chat' }).click();
  await expect(page.getByRole('combobox', { name: 'Modo de resposta', exact: true })).toHaveValue(
    'thinking',
  );
  await page.goto('/settings/account');
  await expect(page.getByText('Não vinculado')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Adicionar e-mail' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Editar nome', exact: true }).click();
  const field = page.getByLabel('Nome completo');
  await expect(field).toBeFocused();
  await field.fill('Minha edição');
  const save = page.getByRole('button', { name: 'Salvar perfil' });
  await save.click();
  await expect(page.getByText(/Nome da outra aba/)).toBeVisible();
  await expect(field).toHaveValue('Minha edição');
  await expect(save).toBeDisabled();
  await page.getByRole('button', { name: /Manter meu texto/ }).click();
  await expect(field).toHaveValue('Minha edição');
  await save.click();
  await expect(page.getByText('Perfil salvo.')).toBeVisible();
  const settingsButton = page.getByRole('button', { name: 'Configurações', exact: true });
  if (await settingsButton.isVisible()) await settingsButton.click();
  await page.getByRole('link', { name: 'Segurança e login' }).click();
  const sessions = page.getByRole('link', { name: /Sessões ativas/ });
  await expect(sessions).toContainText('2');
  await sessions.click();
  await expect(page.getByText('Chrome · Este dispositivo')).toBeVisible();
  await expect(page.getByText(/Sem nova atividade/)).toHaveCount(2);
  await page.getByRole('button', { name: 'Encerrar', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Cancelar' })).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await expect(page.getByText('Firefox')).toBeVisible();
});
test('armazenamento separa categorias e preserva vínculos ao cancelar', async ({ page }) => {
  await local(page);
  let removed = false;
  await page.route('**/api/v1/tasks/maintenance', (r) => r.fulfill({ json: [] }));
  await page.route('**/api/v1/files/**', (r) => {
    if (r.request().method() === 'DELETE') removed = true;
    const filtered = new URL(r.request().url()).searchParams.get('category');
    return r.fulfill({
      json: {
        used: 3072,
        limit: 2147483648,
        pending: 1024,
        has_more: false,
        categories: {
          files: { count: 0, links: 0, bytes: 0 },
          images: { count: 1, links: 2, bytes: 2048 },
        },
        files:
          filtered === 'images'
            ? [
                {
                  id: id(1),
                  name: 'exemplo.png',
                  size: 2048,
                  state: 'library',
                  project_id: null,
                  conversation_id: null,
                  expires_at: null,
                  remote_expires_at: null,
                },
              ]
            : [],
      },
    });
  });
  await page.goto('/settings/storage');
  await page.setViewportSize({ width: 320, height: 690 });
  await expect(page.getByRole('progressbar')).toHaveAttribute('value', '3072');
  await expect(page.getByText('1 KiB aguardando limpeza.')).toBeVisible();
  const images = page.getByRole('button', { name: /Imagens/ });
  await expect(images).toContainText('2 vínculos');
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
  ).toBeTruthy();
  await images.click();
  await expect(page.getByRole('button', { name: 'Anexar ao chat' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Excluir vínculo' }).click();
  await page.getByRole('button', { name: 'Cancelar' }).click();
  expect(removed).toBeFalsy();
  await page.getByRole('button', { name: 'Visão geral' }).click();
  await expect(images).toBeVisible();
});
