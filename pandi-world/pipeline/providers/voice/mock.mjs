// MOCK ovoz: jim fayl (haqiqiy ovoz YO'Q). Faqat montaj jarayonini sinash uchun.
import fs from 'node:fs';
import { p, run, duration } from '../../lib.mjs';
export default {
  async synthesize({ id, text, episode }) {
    const out = p('build/mock_voice', episode, `${id}.wav`); fs.mkdirSync(p('build/mock_voice', episode), { recursive: true });
    const d = Math.max(1.2, text.split(/\s+/).length * 0.4);
    run('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', `anullsrc=r=44100:cl=mono`, '-t', String(d), out]);
    return { file: out, mock: true, provider: 'mock', duration: duration(out) };
  },
};
