// What the page asks for, checked and cut into pieces. Shared by the computer and the phone version.
import { CLOUD_VOICES, MOODS, STYLES, copyStyleOf, providerOf, styleOf } from './cloud.mjs';
import { ENGINES, engineOf } from './clone.mjs';
import { checkSample } from './wave.mjs';
import { LANGS, VOICES, aroundPauses, merge, pieces, sayable } from './text.mjs';
import { uzbek } from './uzbek.mjs';

export const MAX_TEXT = 50_000;
export class Bad extends Error { constructor(m, status = 400) { super(m); this.status = status; } }
export const newId = () => Array.from(crypto.getRandomValues(new Uint8Array(8)), (b) => b.toString(16).padStart(2, '0')).join('');

const clean = (v, max) => String(v ?? '').replace(/\s+/g, ' ').trim().slice(0, max);
const engine = (v) => { if (!Object.hasOwn(ENGINES, v)) throw new Bad('Nomaʼlum nusxa xizmati.'); return v; };
/** A new voice from a sample: { name, text, lang, engine, consent, audio: base64 WAV } → the voice and its sound. text is what is said in the sample, word for word. */
export function cloneJob(b) {
  const name = String(b.name ?? '').replace(/\s+/g, ' ').trim().slice(0, 30);
  if (!name) throw new Bad('Ovozga nom bering.');
  if (b.consent !== true) throw new Bad('Ovoz egasining roziligisiz nusxa olib boʻlmaydi.');
  const by = engine(b.engine ?? 'openrouter'); let bytes, m;
  try { bytes = Uint8Array.from(atob(b.audio), (c) => c.charCodeAt(0)); } catch { throw new Bad('Ovoz namunasi yoʻq.'); }
  try { m = checkSample(bytes, ENGINES[by].max); } catch (e) { throw new Bad(e.message); }
  return { voice: { id: `own-${newId()}`, name, text: clean(b.text, 4000), lang: clean(b.lang, 5), engine: by, noisy: m.noisy || b.noisy === true, seconds: m.seconds, at: Date.now() }, bytes };
}
/** A saved voice changed: { text, engine }. fresh: it has to be registered at its service anew. */
export function editClone(v, b) {
  const next = { ...v, text: b.text === undefined ? v.text : clean(b.text, 4000), engine: engine(b.engine ?? engineOf(v)), rev: (v.rev ?? 0) + 1 };
  const moved = next.engine !== engineOf(v); return { next, fresh: moved || b.again === true || (next.engine === 'fish' && next.text !== v.text) };
}
export const publicClone = (v) => ({ id: v.id, name: v.name, seconds: v.seconds, said: !!v.text, lang: v.lang, engine: engineOf(v), rev: v.rev ?? 0, stretch: !!ENGINES[engineOf(v)].stretch, gender: 'mening ovozim', cloud: true, own: true });
/** Which services have a key, for the page. mainKey is the one the ready-made voices use. */
export const engineKeys = (mainKey, keys) => ({ openrouter: providerOf(mainKey) === 'openrouter', elevenlabs: !!keys.elevenlabs, fish: !!keys.fish });
export const engineKey = (id, mainKey, keys) => (id === 'openrouter' ? (providerOf(mainKey) === 'openrouter' ? mainKey : '') : keys[id] ?? '');

export function speechJob(b, { key, keys = {}, clones }) {
  const voice = (id) => VOICES.find((v) => v.id === id) ?? CLOUD_VOICES.find((v) => v.id === id) ?? clones.find((v) => v.id === id) ?? (() => { throw new Bad(`Nomaʼlum ovoz: ${String(id).slice(0, 20)}`); })();
  const turns = Array.isArray(b.turns) ? b.turns : [{ text: b.text, voice: b.voice }];
  if (!turns.length || turns.some((t) => typeof t?.text !== 'string')) throw new Bad('Matn yoʻq.');
  const kinds = new Set(turns.map((t) => (voice(t.voice).sid === undefined ? 'cloud' : 'local'))), cloud = kinds.has('cloud');
  if (kinds.size > 1) throw new Bad('Bitta yozuvda tabiiy va kalitsiz ovozlarni aralashtirib boʻlmaydi.');
  if (b.lang === 'uz' && !cloud) throw new Bad('Oʻzbekcha uchun tabiiy ovozlardan birini tanlang.');
  const own = [...new Set(turns.map((t) => t.voice))].filter((id) => clones.some((c) => c.id === id));
  if (cloud && !key && turns.some((t) => !own.includes(t.voice))) throw new Bad('Tabiiy ovozlar uchun API kalit kiriting.');
  for (const id of own) { const c = clones.find((x) => x.id === id); if (!engineKey(engineOf(c), key, keys)) throw new Bad(`«${c.name}» ovozi ${ENGINES[engineOf(c)].name} kaliti bilan ishlaydi. Kalitni «Ovozim» boʻlimida ulang.`); }
  const style = b.style ?? 'suhbat'; if (!Object.hasOwn(STYLES, style)) throw new Bad('Nomaʼlum uslub.');
  const mood = b.mood ?? 'oddiy'; if (!Object.hasOwn(MOODS, mood)) throw new Bad('Nomaʼlum ohang.');
  const direction = String(b.direction ?? '').replace(/\s+/g, ' ').trim().slice(0, 300);
  if (b.lang !== 'uz' && !LANGS.includes(b.lang)) throw new Bad(`Bu til qoʻllanmaydi: ${String(b.lang).slice(0, 10)}`);
  const speed = Number(b.speed ?? 1), steps = Number(b.steps ?? 12), format = b.format ?? 'mp3';
  if (!(speed >= 0.6 && speed <= 1.6)) throw new Bad('Tezlik 0.6 va 1.6 orasida boʻlsin.');
  if (!(Number.isInteger(steps) && steps >= 2 && steps <= 20)) throw new Bad('Sifat 2 va 20 orasida boʻlsin.');
  if (!['mp3', 'wav'].includes(format)) throw new Bad('Format mp3 yoki wav boʻlsin.');
  const chars = turns.reduce((s, t) => s + t.text.length, 0);
  if (chars > MAX_TEXT) throw new Bad(`Matn juda uzun: ${chars} belgi, chegara ${MAX_TEXT}.`, 413);
  let parts = turns.flatMap((t, turn) => { const v = voice(t.voice), p = pieces(sayable(b.lang === 'uz' && own.includes(v.id) ? aroundPauses(t.text, uzbek) : t.text, b.lang)).map((x) => ({ ...x, turn, voice: v.id, sid: v.sid, tempo: v.tempo })); if (p.length) p.at(-1).pause = 0.55; return p; });
  if (!parts.length) throw new Bad('Oʻqiladigan matn yoʻq.');
  parts.at(-1).pause = 0;
  if (cloud) parts = merge(parts, (p) => (own.includes(p.voice) ? 280 : 600));
  return { own, msg: { cloud: cloud && styleOf({ style, mood, direction, lang: b.lang, speed }), copyStyle: copyStyleOf({ mood, direction }), raw: b.raw === true, id: newId(), op: 'speak', parts, lang: b.lang, speed, steps, format }, chars, voices: [...new Set(turns.map((t) => t.voice))], text: turns.length > 1 ? turns.map((t) => `${t.speaker ? `${t.speaker}: ` : ''}${t.text}`).join('\n') : turns[0].text };
}

const str = (v, max) => String(v ?? '').slice(0, max), num = (v, min, max, d) => (Number.isFinite(v) ? Math.min(max, Math.max(min, v)) : d);
export const MAX_CHUNKS = 2000, MAX_CHUNK_BYTES = 24_000_000;
/** A project as the page saves it: the script, its settings and the chunks. Their sound is stored separately, one file each. */
export function projectJob(b, id, at) {
  if (!Array.isArray(b.chunks) || !b.chunks.length || b.chunks.length > MAX_CHUNKS || typeof b.text !== 'string' || b.text.length > MAX_TEXT * 1.2) throw new Bad('Loyiha notoʻgʻri.');
  const s = b.set ?? {};
  return {
    id, kind: 'audio', v: 2, at: at ?? Date.now(), tab: b.tab === 'dialog' ? 'dialog' : 'ovoz', name: str(b.name, 80).replace(/\s+/g, ' ').trim(), text: b.text, lang: str(b.lang, 5), seconds: num(b.seconds, 0, 1e6, 0),
    voices: [...new Set(b.chunks.map((c) => str(c?.voice, 40)))],
    set: { style: str(s.style, 20), mood: str(s.mood, 20), direction: str(s.direction, 300), speed: num(s.speed, 0.6, 1.6, 1), pause: num(s.pause, 0, 3, 0), steps: num(s.steps, 2, 20, 12), cut: s.cut !== false, even: s.even !== false },
    chunks: b.chunks.map((c) => ({ text: str(c?.text, 4000), say: str(c?.say, 8000), voice: str(c?.voice, 40), ...(c?.speaker && { speaker: str(c.speaker, 40) }), key: str(c?.key, 10000), made: num(c?.made, 0.5, 2, 1), ready: c?.ready === true, bits: (Array.isArray(c?.bits) ? c.bits.slice(0, 200) : []).map((x) => ({ text: str(x?.text, 1000), say: str(x?.say, 3000), end: typeof x?.end === 'number' ? num(x.end, 0, 10, 1) : 'sptc'.includes(x?.end) && x.end ? x.end : 's' })) })),
  };
}
