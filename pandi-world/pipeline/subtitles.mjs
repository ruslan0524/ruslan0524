// Subtitr (SRT) yaratish: dialoglar + ovoz davomiyligidan. Videoga kuydirilgan taglavha bilan bir xil matn.
import fs from 'node:fs';
import { p, loadEpisode, ensure } from './lib.mjs';
const ts = (s) => { const ms = Math.round(s * 1000); const h = String(Math.floor(ms / 3600000)).padStart(2, '0'), m = String(Math.floor(ms / 60000) % 60).padStart(2, '0'), sec = String(Math.floor(ms / 1000) % 60).padStart(2, '0'); return `${h}:${m}:${sec},${String(ms % 1000).padStart(3, '0')}`; };
export const writeSrt = (id) => {
  const ep = loadEpisode(id); const NAME = { pandi: 'Pandi', fox: 'Tulki' };
  const lines = [...ep.dialogue].sort((a, b) => a.start - b.start);
  const out = lines.map((d, i) => `${i + 1}\n${ts(d.start)} --> ${ts(d.start + (ep.timing[d.id] ?? 3))}\n${NAME[d.speaker] ?? d.speaker}: ${d.text}\n`).join('\n');
  ensure(p('output')); const f = p('output', `${id}.uz.srt`); fs.writeFileSync(f, out); return f;
};
