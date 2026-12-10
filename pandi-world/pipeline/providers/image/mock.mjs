// MOCK rasm adapteri: haqiqiy rasm YARATMAYDI. Faqat bo'sh joy (placeholder) fayl yozadi va mock=true deb belgilaydi.
import fs from 'node:fs';
import path from 'node:path';
import { run } from '../../lib.mjs';
export default {
  async generate({ prompt, width = 1080, height = 1920, out }) {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    run('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', `color=c=0x8a7fb8:s=${width}x${height}:d=1`, '-frames:v', '1', out]);
    fs.writeFileSync(out + '.prompt.txt', prompt);
    return { file: out, mock: true, provider: 'mock', note: 'PLACEHOLDER: haqiqiy rasm generatsiya qilinmadi' };
  },
};
