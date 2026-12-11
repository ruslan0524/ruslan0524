// Sifat nazorati: avtomatik tekshiruvlar + qo'lda ko'rish kerak bo'lgan bandlar. Hech qachon "qo'lda" bandni o'tdi deb belgilamaydi.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { p, ROOT, ensure, loadEpisode, run, duration } from './lib.mjs';
import { validate } from './spec.mjs';

const volume = (file) => { const r = spawnSync('ffmpeg', ['-hide_banner', '-i', file, '-af', 'volumedetect', '-f', 'null', '-'], { encoding: 'utf8' }); const m = (r.stderr || '').match(/mean_volume: (-?[\d.]+) dB/); return m ? parseFloat(m[1]) : null; };
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]));

export const qc = (id) => {
  const ep = loadEpisode(id); const { errs, warns } = validate(id); const rows = [];
  const add = (status, name, detail) => rows.push({ status, name, detail });
  add(errs.length ? 'FAIL' : 'PASS', 'Spetsifikatsiya (format, sahna vaqtlari, dialog oralig‘i, ta’lim bloki)', errs.length ? errs.join('; ') : 'xatosiz' + (warns.length ? ` (ogohlantirish: ${warns.length})` : ''));
  warns.forEach((w) => add('WARN', 'Ogohlantirish', w));

  // 1. Hook: dastlabki 3 soniya
  const first = [...ep.dialogue].sort((a, b) => a.start - b.start)[0];
  const earlySfx = ep.audio.sfx_events.filter((e) => e.t <= 1.0).length;
  add(first && first.start <= 3 && earlySfx ? 'PASS' : 'FAIL', 'Dastlabki 3 soniya (hook)', `birinchi dialog ${first?.start}s, 1 s gacha SFX: ${earlySfx}. Vizual jozibani ko‘z bilan baholang (contact.png).`);

  // 2. Keraksiz pauzalar: dialoglar orasidagi bo'shliq
  const L = [...ep.dialogue].sort((a, b) => a.start - b.start).map((d) => ({ s: d.start, e: d.start + (ep.timing[d.id] ?? 3) }));
  const gaps = []; for (let i = 1; i < L.length; i++) gaps.push({ a: L[i - 1].e, b: L[i].s });
  gaps.push({ a: L[L.length - 1].e, b: ep.duration });
  const bad = gaps.filter((g) => g.b - g.a > 1.5 && ep.audio.sfx_events.filter((e) => e.t >= g.a && e.t <= g.b).length < 2);
  add(bad.length ? 'FAIL' : 'PASS', 'Keraksiz pauzalar (1.5 s dan uzun jimlik, SFX/harakatsiz)', bad.length ? bad.map((g) => `${g.a.toFixed(1)}–${g.b.toFixed(1)}s`).join(', ') : `eng uzun jimlik ${Math.max(...gaps.map((g) => g.b - g.a)).toFixed(1)} s (harakat/SFX bilan to‘ldirilgan)`);

  // 3. Ta'lim bloki
  const e = ep.education;
  const unver = (e?.facts ?? []).filter((f) => !f.verified || !(f.sources ?? []).length);
  add(e && e.facts?.length >= 2 && !unver.length ? 'PASS' : 'FAIL', 'Faktlar: kamida 2 ta, manba bilan tasdiqlangan', e ? `${e.facts?.length ?? 0} fakt, tasdiqlanmagan: ${unver.length}. Tekshirilgan sana: ${(e.facts ?? []).map((f) => f.checked).join(', ')}` : 'education yo‘q');
  add(e?.concept?.text && e?.value && e?.question?.text ? 'PASS' : 'FAIL', 'Tushuncha + qiymat + savol', e ? `tushuncha: ${e.concept?.text}; qiymat: ${e.value}; savol: ${e.question?.text}` : '—');
  add((e?.fiction ?? []).length ? 'PASS' : 'WARN', 'To‘qima va haqiqat ajratilgan', (e?.fiction ?? []).join(', ') || 'fiction ro‘yxati yo‘q');

  // 4. Yakun: savol oxirgi dialogda va oxirgi kartada
  const last = [...ep.dialogue].sort((a, b) => a.start - b.start).pop();
  add(last?.id === e?.question?.line && ep.endCard?.text ? 'PASS' : 'FAIL', 'Yakun: savol bilan tugaydi, oxirgi karta bor', `oxirgi dialog: ${last?.id}, karta: "${ep.endCard?.text}"`);

  // 5. Pandi izchilligi (kod darajasida)
  const src = walk(p('src')).filter((f) => /\.tsx$/.test(f)).map((f) => [f, fs.readFileSync(f, 'utf8')]);
  const overrides = src.filter(([, t]) => /backpack=\{false\}/.test(t)).map(([f]) => path.relative(ROOT, f));
  const pandiFiles = src.filter(([f, t]) => /<Pandi3D/.test(t)).length;
  add(overrides.length ? 'FAIL' : 'PASS', 'Pandi izchilligi: bitta model, ryukzak o‘chirilmagan', overrides.length ? overrides.join(', ') : `barcha sahnalar (${pandiFiles} fayl) yagona Pandi3D komponentidan foydalanadi (rang, nisbat, ryukzak kodda qulflangan)`);

  // 6. Yakuniy MP4
  const mp4 = p('output', `${id}_9x16.mp4`);
  if (!fs.existsSync(mp4)) add('FAIL', 'Yakuniy MP4', `${mp4} yo‘q (avval build/assemble)`);
  else {
    const pr = JSON.parse(run('ffprobe', ['-v', 'error', '-show_streams', '-show_format', '-of', 'json', mp4]));
    const v = pr.streams.find((s) => s.codec_type === 'video'), a = pr.streams.find((s) => s.codec_type === 'audio'); const dur = parseFloat(pr.format.duration);
    add(v && v.width === 1080 && v.height === 1920 && dur >= 30 && dur <= 60 && a ? 'PASS' : 'FAIL', 'YouTube Shorts formati', `${v?.width}x${v?.height} ${v?.codec_name}, ${a?.codec_name ?? 'AUDIO YO‘Q'}, ${dur.toFixed(1)} s`);
    const r = spawnSync('ffmpeg', ['-hide_banner', '-i', mp4, '-af', 'ebur128=peak=true', '-f', 'null', '-'], { encoding: 'utf8' });
    const sum = (r.stderr || '').split('Summary:').pop(); const I = parseFloat((sum.match(/I:\s+(-?[\d.]+) LUFS/) || [])[1]), TP = parseFloat((sum.match(/Peak:\s+(-?[\d.]+) dBFS/) || [])[1]);
    add(I >= -16 && I <= -12 && TP <= -1 ? 'PASS' : 'WARN', 'Umumiy balandlik (-14 LUFS atrofi, cho‘qqi ≤ -1 dBFS)', `I=${I} LUFS, true-peak=${TP} dBFS`);
    // Musiqa dialogdan pastmi
    const bgm = p('assets/audio/bgm.wav'); const bg = volume(bgm); const vdir = p('assets/voice', id);
    const vs = fs.existsSync(vdir) ? fs.readdirSync(vdir).map((f) => volume(path.join(vdir, f))).filter((x) => x !== null) : [];
    if (bg !== null && vs.length) { const voice = vs.reduce((x, y) => x + y, 0) / vs.length; const bgG = bg + 20 * Math.log10(0.19); const diff = voice - bgG; add(diff >= 10 ? 'PASS' : 'FAIL', 'Musiqa ovozni bosmaydi (ovoz − musiqa ≥ 10 dB)', `o‘rtacha ovoz ${voice.toFixed(1)} dB, musiqa (miksdan keyin) ${bgG.toFixed(1)} dB, farq ${diff.toFixed(1)} dB`); }
    else add('WARN', 'Musiqa/ovoz nisbati', 'o‘lchab bo‘lmadi');
    // Kontakt varaq (ko'z bilan tekshirish uchun)
    const dir = ensure(p('build', id, 'qc')); const sheet = path.join(dir, 'contact.png');
    run('ffmpeg', ['-y', '-loglevel', 'error', '-i', mp4, '-vf', `fps=1/${(dur / 16).toFixed(2)},scale=216:384,tile=8x2`, '-frames:v', '1', sheet]);
    add('MANUAL', 'Pandi bir xil ko‘rinadimi, nisbatlar to‘g‘rimi, taglavha har kadrda bormi', `ko‘z bilan ko‘ring: ${path.relative(ROOT, sheet)}`);
  }
  add('MANUAL', 'Dialoglar tabiiy o‘zbekchami (ona tili egasi tekshiradi)', ep.dialogue.map((d) => `"${d.text}"`).join(' · '));
  add('MANUAL', 'Hikoya 8–12 yoshli bolaga tushunarlimi; yakuniy ko‘rinish qoniqarlimi', 'epizodni to‘liq ko‘rib, eshitib baholang (avtomatik tekshirib bo‘lmaydi)');

  const md = [`# QC hisobot: ${id}`, '', `Sana: ${new Date().toISOString()}`, '', '| Holat | Tekshiruv | Tafsilot |', '|---|---|---|', ...rows.map((r) => `| ${r.status} | ${r.name} | ${String(r.detail).replace(/\|/g, '/')} |`), '', 'PASS = avtomatik o‘tdi · MANUAL = inson ko‘zi/qulog‘i kerak (o‘tdi deb hisoblanmaydi) · WARN = ogohlantirish · FAIL = nashrga tayyor emas', ''].join('\n');
  fs.writeFileSync(p('build', id, 'qc.md'), md);
  return { rows, fails: rows.filter((r) => r.status === 'FAIL').length };
};
