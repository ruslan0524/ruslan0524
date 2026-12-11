// Brief (manzil, g'oya, faktlar, qahramonlar) -> epizod JSON qoralamasi, ssenariy, storyboard, ovoz qatorlari, ovoz dizayni.
// DIQQAT: bu shablon asosida qoralama yaratadi (AI yozmaydi). Dialog matnlarini yozib, faktlarni tekshirib, sahna kodini qo'shish sizning ishingiz.
import fs from 'node:fs';
import { p, readJson, writeJson, ensure } from './lib.mjs';

const BEATS = [
  { beat: 'HOOK', name: 'Hook', start: 0, end: 7, goal: 'Birinchi 3 soniyada kutilmagan, kulgili yoki sirli narsa', camera: 'tez, jozibali kadr: obyekt kameraga uchib keladi', mood: 'startled -> curious' },
  { beat: 'ADVENTURE', name: 'Sarguzasht', start: 7, end: 21, goal: 'Pandi yangi joy / qahramon / muammoga duch keladi', camera: 'ikki kishilik kadr, sekin yaqinlashish, joyni ochib beruvchi tilt', mood: 'curious, playful' },
  { beat: 'DISCOVERY', name: 'Kashfiyot', start: 21, end: 35, goal: '2 ta qiziqarli, ANIQ fakt — suhbat va harakat orqali', camera: 'kuzatuvchi kadr, joy chiroyi', mood: 'amazed' },
  { beat: 'FUNNY', name: 'Kulgili/hayajonli lahza', start: 35, end: 47, goal: 'Hazil, kutilmagan hodisa yoki kichik sinov', camera: 'dinamik harakat, qisqa silkinish', mood: 'panic -> relief' },
  { beat: 'ENDING', name: 'Yakun va savol', start: 47, end: 59, goal: 'Mini-hikoya yechimi, keyingi sarguzasht, bolalarga savol', camera: 'sekin yaqinlashish, Pandi kameraga gapiradi', mood: 'excited, friendly' },
];
export const plan = (id) => {
  const bf = p('briefs', `${id}.json`); if (!fs.existsSync(bf)) throw new Error(`Brief yo'q: ${bf}. briefs/ep02.json namunasiga qarang.`);
  const b = readJson(bf); const n = id.replace(/\D/g, '');
  const sc = BEATS.map((x, i) => ({ id: i + 1, name: x.name, start: x.start, end: x.end, beat: x.beat, characters: i === 0 ? ['pandi'] : ['pandi', ...(b.characters ?? []).map((c) => c.id)],
    location: b.destination, environment: `TODO: ${b.destination} — ${b.idea}`, camera: x.camera, lighting: 'TODO', expression: x.mood, action: `TODO (${x.goal})`, sfx: [] }));
  const facts = (b.facts ?? []).map((f, i) => ({ id: `f${i + 1}`, text: f.text, line: 'TODO', verified: false, sources: f.sources ?? [], checked: null }));
  const ep = {
    id, status: 'draft', series: 'Pandi: The World Adventurer', title: `${n}-qism: ${b.title}`, titleCard: { title: 'PANDI', sub: `Dunyo sarguzashti · ${n}-qism` },
    language: 'uz', audience: '8-12 yosh', platform: 'YouTube Shorts', aspect: '9:16', width: 1080, height: 1920, fps: 30, duration: 59,
    composition: `Pandi${id[0].toUpperCase()}${id.slice(1)}`, characters: ['pandi', ...(b.characters ?? []).map((c) => c.id)], scenes: sc,
    dialogue: BEATS.map((x, i) => ({ id: `s${i + 1}_pandi`, scene: i + 1, speaker: 'pandi', start: x.start + 0.7, text: `TODO: ${x.beat} qatori`, tts: '[cheerful] TODO' })),
    education: { destination: b.destination, facts, concept: { text: b.concept ?? 'TODO', line: 'TODO' }, value: b.value ?? 'TODO', question: { text: b.question?.text ?? 'TODO', answer: b.question?.answer ?? 'TODO', line: 'TODO' }, fiction: b.fiction ?? [] },
    endCard: { text: b.question?.text ?? 'TODO', sub: 'Javobni izohda yozing!', start: 54 },
    audio: { music: { style: b.music ?? 'playful orchestral adventure', gain_db: -22 }, sfx_events: [] },
  };
  writeJson(p('episodes', `${id}.json`), ep); writeJson(p('episodes', `${id}.timing.json`), {});
  const dir = ensure(p('build', id, 'plan'));
  fs.writeFileSync(`${dir}/script.md`, [`# ${ep.title}`, '', `Manzil: ${b.destination}`, `G'oya: ${b.idea}`, '', ...BEATS.map((x) => `## ${x.beat} (${x.start}–${x.end} s)\nMaqsad: ${x.goal}\nDialog: TODO\n`), '## Ta’lim', ...facts.map((f) => `- Fakt: ${f.text} (manba: ${(f.sources ?? []).join(', ') || 'TEKSHIRILMAGAN'})`), `- Tushuncha: ${b.concept ?? 'TODO'}`, `- Qiymat: ${b.value ?? 'TODO'}`, `- Savol: ${b.question?.text ?? 'TODO'} (javob: ${b.question?.answer ?? 'TODO'})`].join('\n'));
  fs.writeFileSync(`${dir}/storyboard.md`, sc.map((s) => `### Sahna ${s.id} · ${s.beat} · ${s.start}–${s.end} s\n- Kamera: ${s.camera}\n- Kayfiyat: ${s.expression}\n- Qahramonlar: ${s.characters.join(', ')}\n- Harakat: ${s.action}\n`).join('\n'));
  fs.writeFileSync(`${dir}/voice_lines.md`, `# Ovoz qatorlari\n\n${ep.dialogue.map((d) => `- ${d.id} (${d.speaker}) @${d.start}s — ${d.text}`).join('\n')}\n\nOvoz: Pandi = Pnky (bbhGidhi3NEVUcUNtVpE), Tulki = Dilzoda (dQR1p9Ft6NUixxE7xn1l). Hissiyot teglari: [excited] [curious] [laughing] [panicked]...\n`);
  fs.writeFileSync(`${dir}/sound_design.md`, `# Ovoz dizayni\n\nMusiqa: ${ep.audio.music.style}\nMavjud SFX: ${fs.readdirSync(p('assets/sfx')).map((f) => f.replace('.wav', '')).join(', ')}\nYangi SFX kerak bo'lsa pipeline/synth.py ga funksiya qo'shing.\nHar bir sahnaga kamida 2 SFX va bitta muhit tovushi qo'ying (audio.sfx_events).\n`);
  return { file: p('episodes', `${id}.json`), dir };
};
