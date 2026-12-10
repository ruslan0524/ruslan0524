#!/usr/bin/env node
// Pandi ishlab chiqarish tizimi. Ishlatish: node pipeline/cli.mjs <buyruq> <epizod> [parametrlar]
import fs from 'node:fs';
import path from 'node:path';
import { p, loadEnv, loadEpisode, loadCharacters, readJson, writeJson, ensure, readManifest, recordStage, log, duration } from './lib.mjs';
import { validate } from './spec.mjs';
import { buildPrompts } from './prompts.mjs';
import { getProvider } from './providers/index.mjs';
import { mixAudio, concatVideo, mux } from './assemble.mjs';

loadEnv();
const [cmd, id = 'ep01', ...rest] = process.argv.slice(2);
const flag = (k) => rest.includes('--' + k);
const opt = (k) => { const i = rest.indexOf('--' + k); return i < 0 ? undefined : rest[i + 1]; };

const cmds = {
  async validate() {
    const { errs, warns } = validate(id);
    warns.forEach((w) => log('  ⚠', w)); errs.forEach((e) => log('  ✗', e));
    log(errs.length ? `XATO: ${errs.length} ta muammo` : `OK: ${id} spetsifikatsiyasi to‘g‘ri`);
    if (errs.length) process.exit(1);
  },
  async prompts() {
    const pr = buildPrompts(id); const dir = ensure(p('build', id, 'prompts'));
    for (const s of pr) writeJson(path.join(dir, `scene_${s.scene}.json`), s);
    fs.writeFileSync(path.join(dir, 'prompts.md'), pr.map((s) => `## Sahna ${s.scene}: ${s.name} (${s.start}–${s.end} s)\n\n### Rasm prompti\n${s.image_prompt}\n\n### Video prompti\n${s.video_prompt}\n\n### Negative\n${s.negative_prompt}\n`).join('\n'));
    recordStage(id, 'prompts', { provider: 'builtin', mock: false, count: pr.length });
    log(`✓ ${pr.length} ta sahna prompti: build/${id}/prompts/`);
  },
  async images() {
    const { name, impl } = await getProvider('image'); const pr = buildPrompts(id); const dir = ensure(p('build', id, 'images')); let mock = false;
    for (const s of pr) { const r = await impl.generate({ prompt: s.image_prompt, negative: s.negative_prompt, references: s.references, out: path.join(dir, `scene_${s.scene}.png`) }); mock ||= r.mock; log(`  sahna ${s.scene}: ${r.mock ? 'MOCK (placeholder)' : 'haqiqiy'} [${r.provider}]`); }
    recordStage(id, 'images', { provider: name, mock, count: pr.length });
  },
  async voices() {
    const ep = loadEpisode(id); const chars = loadCharacters(ep); const { name, impl } = await getProvider('voice');
    const timing = {}; let mock = false;
    for (const d of ep.dialogue) {
      const r = await impl.synthesize({ id: d.id, text: d.tts || d.text, voice: chars[d.speaker].voice });
      timing[d.id] = Math.round(r.duration * 100) / 100; mock ||= r.mock; log(`  ${d.id}: ${r.duration.toFixed(2)} s [${r.provider}${r.mock ? ' MOCK' : ''}]`);
    }
    writeJson(p('episodes', `${id}.timing.json`), { $comment: "Ovoz davomiyligi (s). `voices` buyrug'i yangilaydi.", ...timing });
    recordStage(id, 'voices', { provider: name, mock, lines: ep.dialogue.length });
  },
  async audio() {
    const ep = loadEpisode(id); const chars = loadCharacters(ep); const { impl, name } = await getProvider('voice');
    const voices = {}; let mock = false;
    for (const d of ep.dialogue) { voices[d.id] = await impl.synthesize({ id: d.id, text: d.text, voice: chars[d.speaker].voice }); mock ||= voices[d.id].mock; }
    const out = mixAudio(id, voices);
    recordStage(id, 'audio', { provider: `${name}+synth`, mock, file: out });
    log(`✓ miks: ${out}`);
  },
  async video() {
    const { name, impl } = await getProvider('video'); const ep = loadEpisode(id); const pr = buildPrompts(id);
    const only = opt('scene'); const dir = ensure(p('build', id, 'video')); let mock = false; const files = [];
    for (const s of pr) {
      const out = path.join(dir, `scene_${s.scene}.mp4`); files.push(out);
      if (only && +only !== s.scene) { if (!fs.existsSync(out)) throw new Error(`sahna ${s.scene} hali render qilinmagan`); continue; }
      log(`▶ sahna ${s.scene}: ${s.name} (${s.duration} s) [${name}]`);
      const r = await impl.generate({ scene: s, prompt: s.video_prompt, negative: s.negative_prompt, image: p('build', id, 'images', `scene_${s.scene}.png`), out, fps: ep.fps, composition: ep.composition });
      mock ||= r.mock;
    }
    const full = concatVideo(id, files);
    recordStage(id, 'video', { provider: name, mock, file: full });
    log(`✓ video: ${full}`);
  },
  async assemble() {
    const m = readManifest(id); const v = m.stages.video, a = m.stages.audio;
    if (!v || !a) throw new Error('Avval `video` va `audio` bosqichlarini bajaring');
    const out = mux(id, v.file, a.file);
    const mocks = Object.entries(m.stages).filter(([, s]) => s.mock).map(([k]) => k);
    recordStage(id, 'assemble', { provider: 'ffmpeg', mock: mocks.length > 0, file: out, mockStages: mocks });
    log(mocks.length ? `⚠ OGOHLANTIRISH: bu fayl HAQIQIY EMAS — mock bosqichlar: ${mocks.join(', ')}` : '✓ Barcha bosqichlar haqiqiy (mock yo‘q)');
  },
  async status() {
    const m = readManifest(id); if (!Object.keys(m.stages).length) return log('Hali hech narsa bajarilmagan');
    for (const [k, s] of Object.entries(m.stages)) log(`${s.mock ? '⚠ MOCK ' : '✓      '} ${k.padEnd(9)} ${s.provider}  ${s.at}`);
  },
  async build() {
    const { errs } = validate(id); if (errs.length) { errs.forEach((e) => log('  ✗', e)); throw new Error('Spetsifikatsiya xatolari bor'); }
    await cmds.prompts();
    if (flag('with-images')) await cmds.images();
    await cmds.voices(); await cmds.validate(); await cmds.audio(); await cmds.video(); await cmds.assemble();
  },
  async 'new-episode'() {
    const f = p('episodes', `${id}.json`); if (fs.existsSync(f)) throw new Error(`${f} allaqachon bor`);
    const t = readJson(p('episodes/ep01.json'));
    const n = id.replace(/\D/g, '');
    writeJson(f, { ...t, id, composition: `Pandi${id[0].toUpperCase()}${id.slice(1)}`, title: `${n}-qism: ${rest.join(' ') || 'Yangi sarguzasht'}`, scenes: t.scenes.slice(0, 1).map((s) => ({ ...s, id: 1, start: 0, end: 10, name: 'TODO', location: 'TODO', environment: 'TODO', camera: 'TODO', lighting: 'TODO', expression: 'TODO', action: 'TODO' })), dialogue: [{ id: 's1_pandi', scene: 1, speaker: 'pandi', start: 1, text: 'TODO', tts: 'TODO' }], duration: 10, endCard: { text: 'Davomi bor...', start: 8 } });
    writeJson(p('episodes', `${id}.timing.json`), {});
    log(`✓ ${f} yaratildi. Keyingi qadamlar: README.md → "Keyingi epizod"`);
  },
};
if (!cmds[cmd]) { log(`Buyruqlar: ${Object.keys(cmds).join(', ')}\nMasalan: node pipeline/cli.mjs build ep01`); process.exit(cmd ? 1 : 0); }
cmds[cmd]().catch((e) => { console.error('\n✗ ' + e.message); process.exit(1); });
