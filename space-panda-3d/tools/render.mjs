// Ishlatish:
//   node tools/render.mjs --test                          (5 soniyalik sinov, ikkala format, ovoz bilan)
//   node tools/render.mjs --comp SpacePanda16x9 --out output/space_panda_16x9.mp4 [--from 0 --to 1199 --still 150 --conc 4]
import path from 'node:path';
import fs from 'node:fs';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { bundle } from '@remotion/bundler';
import { renderMedia, renderStill, selectComposition } from '@remotion/renderer';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i < 0 ? d : (process.argv[i + 1]?.startsWith('--') || process.argv[i + 1] === undefined ? true : process.argv[i + 1]); };
const BROWSER = process.env.CHROME_PATH || '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome';
const common = {
  browserExecutable: fs.existsSync(BROWSER) ? BROWSER : undefined,
  chromiumOptions: { gl: process.env.GL || 'angle', disableWebSecurity: false },
  logLevel: 'warn',
};
const serveUrl = await bundle({ entryPoint: path.join(root, 'src/index.ts'), onProgress: () => {} });

async function one({ comp, out, from, to, conc, still, audio }) {
  const composition = await selectComposition({ serveUrl, id: comp, ...common });
  if (still !== undefined) {
    await renderStill({ composition, serveUrl, output: out, frame: +still, ...common });
    console.log('kadr:', out); return;
  }
  const silent = out.replace(/\.mp4$/, '.silent.mp4');
  const t0 = Date.now();
  await renderMedia({
    composition, serveUrl, codec: 'h264', outputLocation: silent, crf: 18, pixelFormat: 'yuv420p',
    concurrency: conc, frameRange: [from, to], ...common,
    onProgress: ({ renderedFrames, encodedFrames }) => { if (renderedFrames % 30 === 0) process.stdout.write(`\r${comp} ${renderedFrames}/${to - from + 1} (${((Date.now() - t0) / 1000).toFixed(0)}s)`); },
  });
  process.stdout.write('\n');
  const mixFile = path.join(root, 'assets/audio/mix.m4a');
  if (fs.existsSync(mixFile)) {
    const ss = from / 30, dur = (to - from + 1) / 30;
    const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', silent, '-ss', String(ss), '-t', String(dur), '-i', mixFile, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], { stdio: 'inherit' });
    if (r.status !== 0) throw new Error('ffmpeg mux xato');
    fs.unlinkSync(silent);
  } else fs.renameSync(silent, out);
  console.log('tayyor:', out);
}

if (arg('test')) {
  fs.mkdirSync(path.join(root, 'preview'), { recursive: true });
  for (const [comp, name] of [['SpacePanda16x9', 'test_16x9'], ['SpacePanda9x16', 'test_9x16']])
    await one({ comp, out: path.join(root, `preview/${name}.mp4`), from: +arg('tfrom', 0), to: +arg('tfrom', 0) + 149, conc: +arg('conc', 1) });
} else {
  const comp = arg('comp', 'SpacePanda16x9');
  const out = path.resolve(root, arg('out', `output/${comp}.mp4`));
  fs.mkdirSync(path.dirname(out), { recursive: true });
  await one({ comp, out, from: +arg('from', 0), to: +arg('to', 1199), conc: +arg('conc', 1), still: arg('still', undefined) });
}
process.exit(0);
