// 4K tezkor render: kadrlar bo'laklarga bo'linib, bir necha brauzerda parallel renderlanadi, so'ng ulanadi.
// Foydalanish: SCALE=2 BLUR=6 WORKERS=3 node scripts/render_parallel.mjs [chiqish.mp4]   (SCALE=2 -> 2160x3840)
import path from 'node:path'; import fs from 'node:fs'; import { spawnSync } from 'node:child_process';
import { bundle } from '@remotion/bundler';
import { renderMedia, selectComposition } from '@remotion/renderer';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const out = path.resolve(process.argv[2] || path.join(root, 'output', 'lernify_cinema_4k_video.mp4'));
const SCALE = +(process.env.SCALE || 2), BLUR = +(process.env.BLUR || 6), WORKERS = +(process.env.WORKERS || 3), CHUNK = +(process.env.CHUNK || 30);
const browser = process.env.CHROME_PATH || '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome';
const common = { browserExecutable: fs.existsSync(browser) ? browser : undefined, logLevel: 'error' };
const serveUrl = await bundle({ entryPoint: path.join(root, 'src/index.ts'), publicDir: path.join(root, 'assets') });
const composition = await selectComposition({ serveUrl, id: 'LernifyCinema', inputProps: { blur: BLUR }, ...common });
const total = composition.durationInFrames; const tmp = path.join(root, 'output', 'chunks'); if (process.env.FRESH) fs.rmSync(tmp, { recursive: true, force: true }); fs.mkdirSync(tmp, { recursive: true });
const chunks = []; for (let a = 0; a < total; a += CHUNK) chunks.push([a, Math.min(total - 1, a + CHUNK - 1)]);
let next = 0, done = 0; const t0 = Date.now();
const worker = async () => { while (next < chunks.length) { const i = next++; const [a, b] = chunks[i];
  const file = path.join(tmp, `c${String(i).padStart(3, '0')}.mp4`); if (fs.existsSync(file) && !fs.existsSync(file + '.part')) { done++; continue; }
  for (let tryN = 0; tryN < 3; tryN++) { try { await renderMedia({ composition, serveUrl, codec: 'h264', outputLocation: path.join(tmp, `c${String(i).padStart(3, '0')}.mp4`), frameRange: [a, b], inputProps: { blur: BLUR }, scale: SCALE, crf: 10, x264Preset: 'veryfast', pixelFormat: 'yuv420p', concurrency: 1, ...common }); break; } catch (e) { console.log('retry chunk', i, String(e).slice(0, 80)); fs.rmSync(file, { force: true }); } }
  done++; console.log(`chunk ${done}/${chunks.length} frames ${a}-${b} (${((Date.now() - t0) / 1000).toFixed(0)}s)`); } };
await Promise.all(Array.from({ length: WORKERS }, worker));
fs.writeFileSync(path.join(tmp, 'list.txt'), chunks.map((_, i) => `file 'c${String(i).padStart(3, '0')}.mp4'`).join('\n'));
const r = spawnSync('ffmpeg', ['-y', '-f', 'concat', '-safe', '0', '-i', path.join(tmp, 'list.txt'), '-c', 'copy', out], { stdio: 'inherit' });
console.log('✓', out, r.status);
