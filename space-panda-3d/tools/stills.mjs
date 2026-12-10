// node tools/stills.mjs out_dir comp:sec,comp:sec ...   (bir marta bundle, ko'p kadr)
import path from 'node:path'; import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { bundle } from '@remotion/bundler';
import { renderStill, selectComposition } from '@remotion/renderer';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const [outDir, list] = process.argv.slice(2);
fs.mkdirSync(outDir, { recursive: true });
const common = { browserExecutable: '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome', chromiumOptions: { gl: 'angle' }, logLevel: 'error' };
const serveUrl = await bundle({ entryPoint: path.join(root, 'src/index.ts') });
for (const item of list.split(',')) {
  const [comp, sec] = item.split(':');
  const composition = await selectComposition({ serveUrl, id: comp, ...common });
  const out = path.join(outDir, `${comp}_${sec}.png`);
  await renderStill({ composition, serveUrl, output: out, frame: Math.round(+sec * 30), ...common });
  console.log(out);
}
process.exit(0);
