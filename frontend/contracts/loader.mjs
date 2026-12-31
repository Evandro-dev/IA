// Resolve the same aliases as Vite for local, type-stripped Node probes.
import { registerHooks } from 'node:module';
import { existsSync } from 'node:fs';

const src = new URL('../src/', import.meta.url);
registerHooks({
  resolve(name, context, next) {
    const parent = context.parentURL;
    if (parent?.startsWith(src.href)) {
      const target = name.startsWith('@shared/')
        ? new URL('shared/' + name.slice(8), src)
        : name.startsWith('@/')
          ? new URL(name.slice(2), src)
          : name.startsWith('.')
            ? new URL(name, parent)
            : null;
      if (target?.href.startsWith(src.href)) {
        for (const suffix of ['.ts', '/index.ts']) {
          const url = target.href + suffix;
          if (existsSync(new URL(url))) return { shortCircuit: true, url };
        }
      }
    }
    return next(name, context);
  },
});
