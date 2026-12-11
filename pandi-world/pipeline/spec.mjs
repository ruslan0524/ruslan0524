// Epizod spetsifikatsiyasini tekshirish (validate).
import fs from 'node:fs';
import { p, loadEpisode, loadCharacters, duration } from './lib.mjs';

export const validate = (id) => {
  const errs = [], warns = [];
  const ep = loadEpisode(id);
  const chars = loadCharacters(ep);
  if (ep.width !== 1080 || ep.height !== 1920) errs.push(`Format 1080x1920 bo'lishi kerak (hozir ${ep.width}x${ep.height})`);
  if (ep.duration < 30 || ep.duration > 60) errs.push(`Davomiylik 30–60 s bo'lishi kerak (hozir ${ep.duration})`);
  let prev = 0;
  for (const s of ep.scenes) {
    if (s.start !== prev) errs.push(`Sahna ${s.id}: boshlanish ${s.start} oldingi tugash ${prev} ga teng emas`);
    prev = s.end;
    for (const k of ['location', 'environment', 'camera', 'lighting', 'expression', 'action']) if (!s[k]) errs.push(`Sahna ${s.id}: '${k}' yo'q (har bir promptga kerak)`);
  }
  if (prev !== ep.duration) errs.push(`Sahnalar yig'indisi ${prev} s, epizod ${ep.duration} s`);
  for (const d of ep.dialogue) {
    const sc = ep.scenes.find((s) => s.id === d.scene);
    if (!sc) { errs.push(`${d.id}: sahna ${d.scene} yo'q`); continue; }
    if (!ep.characters.includes(d.speaker)) errs.push(`${d.id}: '${d.speaker}' xarakteri ro'yxatda yo'q`);
    const dur = ep.timing[d.id];
    if (dur === undefined) warns.push(`${d.id}: ovoz davomiyligi noma'lum (hali ovoz yaratilmagan)`);
    else if (d.start < sc.start || d.start + dur > sc.end) errs.push(`${d.id}: ${d.start}–${(d.start + dur).toFixed(2)} s sahna ${sc.id} (${sc.start}–${sc.end}) oralig'idan chiqib ketdi`);
  }
  const lines = [...ep.dialogue].sort((a, b) => a.start - b.start);
  for (let i = 1; i < lines.length; i++) {
    const a = lines[i - 1], b = lines[i];
    if (ep.timing[a.id] !== undefined && a.start + ep.timing[a.id] > b.start) errs.push(`${a.id} va ${b.id} ustma-ust tushadi`);
  }
  for (const c of Object.values(chars)) if (c.reference_images?.length) for (const r of c.reference_images) if (!fs.existsSync(p(r))) errs.push(`${c.id}: referens rasm topilmadi: ${r}`);
  if (!chars.pandi?.reference_images?.length) warns.push("Pandi uchun referens rasm berilmagan (characters/reference/): tavsif va lokal 3D model asos qilib olinadi");
  // ---- Hikoya va ta'lim qoidalari (seriya standarti) ----
  if (ep.status === 'draft') warns.push('Epizod holati: draft (TODO matnlar bo‘lishi mumkin)');
  if (ep.dialogue.some((d) => /TODO/.test(d.text))) errs.push("Dialoglarda TODO qolgan");
  const edu = ep.education;
  if (ep.status === 'pilot') return { errs, warns: [...warns, 'ep00 — pilot: ta’lim bloki tekshirilmaydi'], ep };
  if (!edu) errs.push("'education' bo'limi yo'q (2 fakt, 1 tushuncha, 1 qiymat, savol kerak)");
  else {
    if ((edu.facts ?? []).length < 2) errs.push("Kamida 2 ta haqiqiy fakt kerak");
    for (const f of edu.facts ?? []) {
      if (!ep.dialogue.some((d) => d.id === f.line)) errs.push(`Fakt ${f.id}: '${f.line}' dialogi topilmadi`);
      if (!f.verified || !(f.sources ?? []).length) warns.push(`Fakt ${f.id} manba bilan tasdiqlanmagan — nashrdan oldin tekshiring`);
    }
    if (!edu.concept?.text) errs.push("Yangi madaniy/geografik tushuncha ('concept') yo'q");
    if (!edu.value) errs.push("Ijobiy qiymat ('value') yo'q");
    if (!edu.question?.text || !edu.question?.answer) errs.push("Bolalarga savol/javob ('question') yo'q");
    else if (ep.endCard?.text && !ep.endCard.text.toLowerCase().includes(edu.question.text.toLowerCase().slice(0, 12))) warns.push("Oxirgi kartadagi matn savolga mos kelmayapti");
  }
  const first = [...ep.dialogue].sort((a, b) => a.start - b.start)[0];
  if (first && first.start > 3) warns.push(`Birinchi dialog ${first.start}s da boshlanadi: HOOK dastlabki 3 soniyada bo'lishi kerak`);
  return { errs, warns, ep };
};
