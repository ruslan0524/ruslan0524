// Ishlatish: node tools/render.mjs --fmt 16x9|9x16 [--from 0 --to 45 --fps 30 --out file.mp4 --audio file.m4a --shot t.png]
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const a = Object.fromEntries(process.argv.slice(2).reduce((r, v, i, arr) => (v.startsWith('--') ? [...r, [v.slice(2), arr[i + 1]]] : r), []));
const fmt = a.fmt || '16x9', fps = +(a.fps || 30), from = +(a.from || 0), to = +(a.to || 45);
const [W, H] = fmt === '9x16' ? [1080, 1920] : [1920, 1080];
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const url = pathToFileURL(path.join(root, 'src/index.html')).href + '?fmt=' + fmt;

const browser = await chromium.launch({ args: ['--no-sandbox', '--allow-file-access-from-files'] });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
page.on('pageerror', (e) => { console.error('PAGE ERROR', e.message); process.exitCode = 1; });
page.on('console', (m) => m.type() === 'error' && console.error('console:', m.text()));
await page.goto(url);
await page.waitForFunction('window.ready === true', null, { timeout: 30000 });

if (a.shot) {                                   // bitta kadr (tekshirish uchun)
  await page.evaluate((t) => window.renderFrame(t), from);
  await page.screenshot({ path: a.shot });
  await browser.close(); process.exit(process.exitCode || 0);
}

const out = path.resolve(a.out || path.join(root, 'preview', `preview_${fmt}.mp4`));
const args = ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-'];
if (a.audio) args.push('-ss', String(from), '-t', String(to - from), '-i', a.audio, '-c:a', 'aac', '-b:a', '192k', '-shortest');
args.push('-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', '-movflags', '+faststart', out);
const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'inherit', 'inherit'] });
const done = new Promise((res) => ff.on('close', res));
const n = Math.round((to - from) * fps), t0 = Date.now();
for (let i = 0; i < n; i++) {
  await page.evaluate((t) => window.renderFrame(t), from + i / fps);
  const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
  if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
  if (i % 60 === 0) process.stdout.write(`\r${fmt} ${i}/${n} kadr (${((Date.now() - t0) / 1000).toFixed(0)}s)`);
}
ff.stdin.end(); const code = await done; await browser.close();
console.log(`\n${code === 0 ? 'tayyor' : 'XATO'}: ${out}`);
process.exit(code);
