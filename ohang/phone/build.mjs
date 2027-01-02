// Puts the studio page and the in-app replacement of the server into ./www
import { build } from 'esbuild';
import { cpSync, mkdirSync, rmSync } from 'node:fs';
import { join } from 'node:path';
const here = import.meta.dirname, www = join(here, 'www'), up = join(here, '..');
rmSync(www, { recursive: true, force: true }); mkdirSync(www);
cpSync(join(up, 'public'), www, { recursive: true, filter: (p) => !p.endsWith('app.js') });
await build({
  entryPoints: [join(here, 'main.mjs')], outfile: join(www, 'app.js'), bundle: true, format: 'esm', target: 'chrome105', minify: true, legalComments: 'eof', logLevel: 'warning',
  nodePaths: [join(up, 'node_modules')], external: ['node:*'],
  plugins: [{ name: 'from-the-server', setup: (b) => { b.onResolve({ filter: /^\/\w+\.mjs$/ }, (a) => ({ path: join(up, a.path) })); } }],
});
