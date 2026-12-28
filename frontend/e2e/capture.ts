import { mkdtemp, readFile } from 'node:fs/promises';
import type { Page } from 'playwright';

type Scan = {
  run: (
    root: Element,
    options: unknown,
  ) => Promise<{ violations: { id: string; nodes: unknown[] }[]; incomplete: { id: string }[] }>;
};
type Screen =
  'login' | 'cadastro' | 'verificacao' | 'recuperacao' | 'conta' | 'seguranca' | 'exclusao';

export async function capturePilot(
  page: Page,
  email: string,
): Promise<(view: Screen) => Promise<void>> {
  if (process.env.ORION_CAPTURE !== '1') return () => Promise.resolve();
  const folder = await mkdtemp('../.tools/orion-capturas-');
  const axe = await readFile('../.tools/orion-a11y/node_modules/axe-core/axe.min.js', 'utf8');
  console.log('Capturas', folder);
  await page.emulateMedia({ reducedMotion: 'reduce', colorScheme: 'dark' });
  return async (view: Screen) => {
    const url = new URL(page.url());
    if (url.origin !== 'http://127.0.0.1:48081' || url.hash || url.search)
      throw Error('URL fora do piloto ou com prova');
    const secret = await page
      .locator('input')
      .evaluateAll((inputs) =>
        inputs.some(
          (input) =>
            input instanceof HTMLInputElement && input.type !== 'checkbox' && !!input.value,
        ),
      );
    if (secret) throw Error('Campo preenchido, captura interrompida');
    const initial = page.viewportSize();
    await page.evaluate(axe);
    for (const width of [320, 360, 390, 768, 1024, 1440]) {
      await page.setViewportSize({ width, height: width >= 768 ? 940 : 844 });
      await page.evaluate(() => document.fonts.ready.then(() => true));
      await page.waitForTimeout(150);
      const overflow = await page.evaluate(() =>
        [
          document.documentElement,
          ...document.querySelectorAll('dialog[open],.auth-content,form'),
        ].some((node) => node.scrollWidth > node.clientWidth + 1),
      );
      if (overflow) throw Error('Overflow em ' + view + ' ' + width);
      await page.screenshot({
        path: folder + '/' + view + '-' + width + '.png',
        animations: 'disabled',
        maskColor: '#646779',
        mask: [
          page.getByText(email, { exact: true }),
          page.getByText('second' + email, { exact: true }),
          page.getByText(/^orion_[a-f0-9]{20}$/),
        ],
      });
      if (width === 390 || width === 1440) {
        const result = await page.evaluate(async () => {
          const { violations, incomplete } = await (
            window as unknown as Window & { axe: Scan }
          ).axe.run(document.querySelector('dialog[open]') ?? document.documentElement, {
            runOnly: {
              type: 'tag',
              values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'],
            },
          });
          return {
            violations: violations.map((v) => v.id + ' ' + v.nodes.length),
            incomplete: incomplete.map((v) => v.id),
          };
        });
        console.log('axe', view, width, JSON.stringify(result));
        if (result.violations.length) process.exitCode = 1;
      }
    }
    if (initial) await page.setViewportSize(initial);
  };
}
