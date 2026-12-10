// MOCK video adapteri: haqiqiy animatsiya YARATMAYDI. Rangli bo'sh klip yozadi va mock=true deb belgilaydi.
import fs from 'node:fs';
import path from 'node:path';
import { run } from '../../lib.mjs';
export default {
  async generate({ scene, out, width = 1080, height = 1920, fps = 30 }) {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    run('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', `color=c=0x4a3f7a:s=${width}x${height}:r=${fps}:d=${scene.duration}`, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', out]);
    return { file: out, mock: true, provider: 'mock', note: 'PLACEHOLDER: haqiqiy video generatsiya qilinmadi' };
  },
};
