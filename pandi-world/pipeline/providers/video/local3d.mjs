// LOKAL 3D RENDER (Remotion + Three.js): tashqi AI kaliti kerak emas. Haqiqiy videoni shu adapter yaratadi.
// Bu Pixar-darajali AI-video EMAS: Pandi'ning o'zimiz qurgan 3D modeli (src/characters/Pandi3D.tsx), shuning uchun har kadrda bir xil.
import fs from 'node:fs';
import path from 'node:path';
import { bundle } from '@remotion/bundler';
import { renderMedia, selectComposition } from '@remotion/renderer';
import { p } from '../../lib.mjs';

let cache;
const setup = async (compId) => {
  if (cache && cache.compId === compId) return cache;
  const browser = process.env.CHROME_PATH || '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome';
  const common = { browserExecutable: fs.existsSync(browser) ? browser : undefined, chromiumOptions: { gl: process.env.GL || 'angle' }, logLevel: 'warn' };
  const serveUrl = await bundle({ entryPoint: p('src/index.ts') });
  const composition = await selectComposition({ serveUrl, id: compId, ...common });
  cache = { compId, common, serveUrl, composition };
  return cache;
};
export default {
  /** Sahna oralig'ini render qiladi. DIQQAT: concurrency=1 — parallel tablarda matn kadrlari tushib qolishi kuzatilgan. */
  async generate({ scene, out, fps = 30, composition: compId = 'PandiEp01' }) {
    const { common, serveUrl, composition } = await setup(compId);
    fs.mkdirSync(path.dirname(out), { recursive: true });
    const from = Math.round(scene.start * fps), to = Math.round(scene.end * fps) - 1;
    const t0 = Date.now();
    await renderMedia({ composition, serveUrl, codec: 'h264', outputLocation: out, crf: 12, pixelFormat: 'yuv420p', concurrency: 1, frameRange: [from, to], ...common,
      onProgress: ({ renderedFrames }) => { if (renderedFrames % 60 === 0) process.stdout.write(`\r  sahna ${scene.scene}: ${renderedFrames}/${to - from + 1} (${((Date.now() - t0) / 1000).toFixed(0)}s)`); } });
    process.stdout.write('\n');
    return { file: out, mock: false, provider: 'local3d' };
  },
};
