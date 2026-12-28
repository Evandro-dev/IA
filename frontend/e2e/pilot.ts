// Only the isolated validation compose project is addressed by this test.
import { randomUUID } from 'node:crypto';
import { capturePilot } from './capture.ts';
import { chromium, request } from 'playwright';
import { z } from 'zod';
const origin = 'http://127.0.0.1:48081';
const email = 'pilot' + randomUUID().replaceAll('-', '') + '@example.org';
const password = randomUUID();
const handle = 'teste' + randomUUID().replaceAll('-', '').slice(0, 12);
const client = await request.newContext({ baseURL: 'http://127.0.0.1:48025' });
const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  page.setDefaultTimeout(12000);
  const capture = await capturePilot(page, email);
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.name));
  await page.route('**/*', (r) =>
    new URL(r.request().url()).origin === origin ? r.continue() : r.abort(),
  );
  const config = await page.request.get(origin + '/api/v1/auth/options');
  z.object({ registration_mode: z.literal('public') }).parse(await config.json());
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  async function proof(purpose: string, recipient = email) {
    for (let i = 0; i < 60; i++) {
      const search = await client.get('/api/v1/search', { params: { query: 'to:' + recipient } });
      const result = z
        .object({ messages: z.array(z.object({ ID: z.string() })) })
        .parse(await search.json());
      for (const row of result.messages) {
        const message = z
          .object({ Text: z.string() })
          .parse(await (await client.get('/api/v1/message/' + row.ID)).json());
        const link = message.Text.split(/\s+/).find((s) =>
          s.startsWith(origin + '/verify#' + purpose + '/'),
        );
        if (!link) continue;
        await page.goto(link);
        await button('Confirmar').waitFor();
        if (page.url() !== origin + '/verify') throw Error('Prova retida no histórico');
        if (purpose === 'signup' && recipient === email) await capture('verificacao');
        await button('Confirmar').click();
        return;
      }
      await new Promise((r) => setTimeout(r, 500));
    }
    throw Error('Mensagem local ausente ' + purpose);
  }
  async function fillPassword(value: string) {
    await page.locator('input[name=password]').fill(value);
    await page.locator('input[name=confirmation]').fill(value);
  }
  async function register(address: string, secret: string) {
    await page.goto(origin + '/login');
    await button('Continuar').waitFor();
    await page.getByRole('link', { name: 'Criar conta' }).waitFor();
    if (address === email) await capture('login');
    await page.getByRole('link', { name: 'Criar conta' }).click();
    await button('Criar conta').waitFor();
    if (address === email) await capture('cadastro');
    await page.getByLabel('E-mail', { exact: true }).fill(address);
    await page.locator('input[name=password]').fill(secret);
    await page.getByLabel('Nome completo').fill('Pessoa de Teste');
    await page.getByLabel(/Aceito os termos/).check();
    await page.getByLabel(/Li o aviso/).check();
    await button('Criar conta').click();
    {
      await page.getByText(/Se o endereço for elegível/).waitFor();
      await proof('signup', address);
      await page.getByText(/Ative a conta/).waitFor();
      await button('Confirmar').click();
    }
    await page.getByText(/Conta criada/).waitFor();
  }
  await register(email, password);
  async function login(value: string, identifier = email) {
    await page.goto(origin + '/login');
    await page.locator('input[name=username]').fill(identifier);
    await button('Continuar').click();
    await page.locator('input[name=password]').fill(value);
    await button('Acessar espaço de trabalho').click();
    await page.getByText(/Mock local/).waitFor();
  }
  await login(password);
  await button('Perfil de Pessoa de Teste').click();
  await page.getByRole('menuitem', { name: 'Configurações' }).click();
  await page.getByRole('link', { name: 'Conta', exact: true }).click();
  await page.getByText(/E-mail verificado/).waitFor();
  await capture('conta');
  await button('Editar nome de exibição').click();
  await page.getByRole('dialog').getByLabel('Nome de exibição').fill('Piloto');
  await button('Salvar perfil').click();
  await page.getByText('Perfil salvo.').waitFor();
  {
    await button('Editar nome de usuário').click();
    await page.getByLabel('Novo nome de usuário').fill(handle);
    await page.locator('input[name=password]').fill(password);
    await page.getByLabel(/Entendo que meu login/).check();
    await button('Salvar nome de usuário').click();
    await page.getByText('Nome de usuário atualizado.').waitFor();
    await page.getByText(handle, { exact: true }).waitFor();
  }
  await page.getByRole('link', { name: 'Segurança e login' }).click();
  await page.getByRole('link', { name: /Sessões ativas/ }).waitFor();
  await capture('seguranca');
  await page.getByRole('button', { name: /Senha Gerencie/ }).click();
  await page.locator('input[name=current]').fill(password);
  const changed = randomUUID();
  await fillPassword(changed);
  await button('Alterar senha').click();
  await page.getByText(/Senha atualizada/).waitFor();
  await page.getByRole('link', { name: /Sessões ativas/ }).click();
  await page.getByText(/Este dispositivo/).waitFor();
  await page.getByText(/Sem nova atividade/).waitFor();
  await page.getByRole('link', { name: 'Armazenamento', exact: true }).click();
  await page.getByRole('progressbar').waitFor();
  await page.getByRole('button', { name: /Imagens/ }).click();
  await page.getByText('Nenhum arquivo nesta página.').waitFor();
  await button('Perfil de Piloto').click();
  await page.getByRole('menuitem', { name: 'Sair' }).click();
  await button('Entrar').waitFor();
  await login(changed, handle);
  await button('Perfil de Piloto').click();
  await page.getByRole('menuitem', { name: 'Sair' }).click();
  await button('Entrar').waitFor();
  await page.goto(origin + '/forgot-password');
  await button('Enviar instruções').waitFor();
  await capture('recuperacao');
  await page.getByLabel('E-mail verificado').fill(email);
  await button('Enviar instruções').click();
  await page.getByText(/Se houver uma conta elegível/).waitFor();
  await proof('reset');
  const next = randomUUID();
  await fillPassword(next);
  await button('Confirmar').click();
  await page.getByText(/Senha redefinida/).waitFor();
  await login(next);
  {
    const alternate = 'recovery' + email;
    await page.goto(origin + '/settings/account');
    await button('Adicionar').click();
    await page.getByLabel('Endereço alternativo').fill(alternate);
    await page.locator('input[name=password]').fill(next);
    await button('Enviar verificação').click();
    await page.getByText(/Abra o link enviado/).waitFor();
    await proof('recovery', alternate);
    await page.locator('input[name=password]').fill(next);
    await button('Confirmar').click();
    await page.getByText(/E-mail alternativo verificado/).waitFor();
    await page.goto(origin + '/settings/account');
    await page.getByText(alternate, { exact: true }).waitFor();
    await button('Remover').click();
    await page.locator('input[name=password]').fill(next);
    await button('Confirmar remoção').click();
    await page.getByText(/E-mail alternativo removido/).waitFor();
  }
  // Five recent confirmations used this account's entire reauthentication window.
  await button('Excluir conta').click();
  await page.locator('input[name=password]').fill(next);
  await page.getByLabel('Digite EXCLUIR para confirmar').fill('EXCLUIR');
  const limited = page.waitForResponse((r) => r.url() === origin + '/api/v1/auth/reauthenticate');
  await button('Agendar exclusão').click();
  if ((await limited).status() !== 429) throw Error('Limite de reautenticação ausente');
  await button('Manter minha conta').click();
  await button('Perfil de Piloto').click();
  await page.getByRole('menuitem', { name: 'Sair' }).click();
  await button('Entrar').waitFor();
  const retiring = 'second' + email;
  const credential = randomUUID();
  await register(retiring, credential);
  await login(credential, retiring);
  await page.goto(origin + '/settings/account');
  await button('Excluir conta').click();
  await page.getByText('30 dias', { exact: true }).waitFor();
  await capture('exclusao');
  await page.locator('input[name=password]').fill(credential);
  await page.getByLabel('Digite EXCLUIR para confirmar').fill('excluir');
  if (await button('Agendar exclusão').isEnabled()) throw Error('Confirmação incorreta');
  await page.getByLabel('Digite EXCLUIR para confirmar').fill('EXCLUIR');
  await button('Agendar exclusão').click();
  await page.getByRole('dialog', { name: 'Exclusão agendada' }).waitFor();
  await page.getByRole('link', { name: 'Voltar para entrar' }).click();
  await page.getByRole('link', { name: 'Cancelar exclusão' }).click();
  await page.locator('input[name=identifier]').fill(retiring);
  await page.locator('input[name=password]').fill(credential);
  await button('Cancelar exclusão').click();
  await page.getByText(/Exclusão cancelada/).waitFor();
  await login(credential, retiring);
  if (errors.length) throw new Error(errors.join(','));
  console.log(
    'Inscrição pública' +
      ', verificação, cadastro, perfil, senha, sessões, armazenamento, recuperação, exclusão agendada, cancelamento e novo login no piloto local passaram.',
  );
} finally {
  await browser.close();
  await client.dispose();
}
