// Tezkor kadrlar: node scripts/stills.mjs <papka> <soniya,soniya,...>
import path from 'node:path'; import fs from 'node:fs';
import { bundle } from '@remotion/bundler';
import { renderStill, selectComposition } from '@remotion/renderer';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const [outDir, list] = process.argv.slice(2); fs.mkdirSync(outDir, { recursive: true });
const browser = process.env.CHROME_PATH || '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome';
const common = { browserExecutable: fs.existsSync(browser) ? browser : undefined, logLevel: 'error' };
const serveUrl = await bundle({ entryPoint: path.join(root, 'src/index.ts'), publicDir: path.join(root, 'assets') });
const composition = await selectComposition({ serveUrl, id: process.env.COMP || 'LernifyCinema', inputProps: { blur: +(process.env.BLUR || 0) }, ...common });
for (const s of list.split(',')) { const out = path.join(outDir, `f_${s}.png`); await renderStill({ composition, scale: +(process.env.SCALE || 1), inputProps: { blur: +(process.env.BLUR || 0) }, serveUrl, output: out, frame: Math.min(composition.durationInFrames - 1, Math.round(+s * composition.fps)), ...common }); console.log(out); }
process.exit(0);
