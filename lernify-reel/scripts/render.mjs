// MP4 eksport: node scripts/render.mjs [chiqish.mp4]   (concurrency=1: matn kadrlari tushib qolmasligi uchun)
import path from 'node:path'; import fs from 'node:fs';
import { bundle } from '@remotion/bundler';
import { renderMedia, selectComposition } from '@remotion/renderer';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const out = path.resolve(process.argv[2] || path.join(root, 'output', 'lernify_cinema_1080x1920.mp4'));
const browser = process.env.CHROME_PATH || '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome';
const common = { browserExecutable: fs.existsSync(browser) ? browser : undefined, logLevel: 'warn' };
const serveUrl = await bundle({ entryPoint: path.join(root, 'src/index.ts'), publicDir: path.join(root, 'assets') });
const composition = await selectComposition({ serveUrl, id: process.env.COMP || 'LernifyCinema', inputProps: { blur: +(process.env.BLUR || 0) }, ...common });
fs.mkdirSync(path.dirname(out), { recursive: true });
const t0 = Date.now();
await renderMedia({ composition, serveUrl, codec: 'h264', outputLocation: out, inputProps: { blur: +(process.env.BLUR || 0) }, crf: 14, pixelFormat: 'yuv420p', concurrency: 1, ...common,
  onProgress: ({ renderedFrames }) => { if (renderedFrames % 60 === 0) process.stdout.write(`\r  ${renderedFrames}/${composition.durationInFrames} (${((Date.now() - t0) / 1000).toFixed(0)}s)`); } });
console.log('\n✓', out);
