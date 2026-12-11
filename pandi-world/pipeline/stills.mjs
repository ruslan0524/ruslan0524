// Tezkor vizual tekshiruv: node pipeline/stills.mjs <chiqish_papka> <soniya,soniya,...> [comp]
import path from 'node:path'; import fs from 'node:fs';
import { bundle } from '@remotion/bundler';
import { renderStill, selectComposition } from '@remotion/renderer';
const [outDir, list, comp = 'PandiEp01'] = process.argv.slice(2);
fs.mkdirSync(outDir, { recursive: true });
const common = { browserExecutable: process.env.CHROME_PATH || '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome', chromiumOptions: { gl: 'angle' }, logLevel: 'error' };
const serveUrl = await bundle({ entryPoint: path.resolve('src/index.ts') });
const composition = await selectComposition({ serveUrl, id: comp, ...common });
for (const s of list.split(',')) {
  const out = path.join(outDir, `${comp}_${s}.png`);
  await renderStill({ composition, serveUrl, scale: +(process.env.SCALE || 1), output: out, frame: Math.round(+s * composition.fps), ...common });
  console.log(out);
}
process.exit(0);
