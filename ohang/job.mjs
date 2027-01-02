// What the page asks for, checked and cut into pieces. Shared by the computer and the phone version.
import { CLOUD_VOICES, STYLES, providerOf, styleOf } from './cloud.mjs';
import { checkSample } from './wave.mjs';
import { LANGS, VOICES, merge, pieces, sayable, uzNumbers } from './text.mjs';

export const MAX_TEXT = 50_000;
export class Bad extends Error { constructor(m, status = 400) { super(m); this.status = status; } }
export const newId = () => Array.from(crypto.getRandomValues(new Uint8Array(8)), (b) => b.toString(16).padStart(2, '0')).join('');

/** A new voice from a sample: { name, text, consent, audio: base64 WAV } → the voice and its sound. */
export function cloneJob(b) {
  const name = String(b.name ?? '').replace(/\s+/g, ' ').trim().slice(0, 30);
  if (!name) throw new Bad('Ovozga nom bering.');
  if (b.consent !== true) throw new Bad('Ovoz egasining roziligisiz nusxa olib boʻlmaydi.');
  let bytes, seconds;
  try { bytes = Uint8Array.from(atob(b.audio), (c) => c.charCodeAt(0)); } catch { throw new Bad('Ovoz namunasi yoʻq.'); }
  try { seconds = checkSample(bytes); } catch (e) { throw new Bad(e.message); }
  return { voice: { id: `own-${newId()}`, name, text: String(b.text ?? '').replace(/\s+/g, ' ').trim().slice(0, 1500), seconds, at: Date.now() }, bytes };
}
export const publicClone = ({ id, name, seconds }) => ({ id, name, seconds, gender: 'mening ovozim', cloud: true, own: true });

export function speechJob(b, { key, clones }) {
  const voice = (id) => VOICES.find((v) => v.id === id) ?? CLOUD_VOICES.find((v) => v.id === id) ?? clones.find((v) => v.id === id) ?? (() => { throw new Bad(`Nomaʼlum ovoz: ${String(id).slice(0, 20)}`); })();
  const turns = Array.isArray(b.turns) ? b.turns : [{ text: b.text, voice: b.voice }];
  if (!turns.length || turns.some((t) => typeof t?.text !== 'string')) throw new Bad('Matn yoʻq.');
  const kinds = new Set(turns.map((t) => (voice(t.voice).sid === undefined ? 'cloud' : 'local'))), cloud = kinds.has('cloud');
  if (kinds.size > 1) throw new Bad('Bitta yozuvda tabiiy va kalitsiz ovozlarni aralashtirib boʻlmaydi.');
  if (b.lang === 'uz' && !cloud) throw new Bad('Oʻzbekcha uchun tabiiy ovozlardan birini tanlang.');
  if (cloud && !key) throw new Bad('Tabiiy ovozlar uchun API kalit kiriting.');
  const own = [...new Set(turns.map((t) => t.voice))].filter((id) => clones.some((c) => c.id === id));
  if (own.length && providerOf(key) !== 'openrouter') throw new Bad('Oʻz ovozingiz OpenRouter kaliti bilan ishlaydi. Google kaliti bunga yetmaydi.');
  const style = b.style ?? 'suhbat'; if (!Object.hasOwn(STYLES, style)) throw new Bad('Nomaʼlum uslub.');
  if (b.lang !== 'uz' && !LANGS.includes(b.lang)) throw new Bad(`Bu til qoʻllanmaydi: ${String(b.lang).slice(0, 10)}`);
  const speed = Number(b.speed ?? 1), steps = Number(b.steps ?? 12), format = b.format ?? 'mp3';
  if (!(speed >= 0.6 && speed <= 1.6)) throw new Bad('Tezlik 0.6 va 1.6 orasida boʻlsin.');
  if (!(Number.isInteger(steps) && steps >= 2 && steps <= 20)) throw new Bad('Sifat 2 va 20 orasida boʻlsin.');
  if (!['mp3', 'wav'].includes(format)) throw new Bad('Format mp3 yoki wav boʻlsin.');
  const chars = turns.reduce((s, t) => s + t.text.length, 0);
  if (chars > MAX_TEXT) throw new Bad(`Matn juda uzun: ${chars} belgi, chegara ${MAX_TEXT}.`, 413);
  let parts = turns.flatMap((t, turn) => { const v = voice(t.voice), p = pieces(sayable(b.lang === 'uz' && own.includes(v.id) ? uzNumbers(t.text) : t.text, b.lang)).map((x) => ({ ...x, turn, voice: v.id, sid: v.sid, tempo: v.tempo })); if (p.length) p.at(-1).pause = 0.55; return p; });
  if (!parts.length) throw new Bad('Oʻqiladigan matn yoʻq.');
  parts.at(-1).pause = 0;
  if (cloud) parts = merge(parts, (p) => (own.includes(p.voice) ? 280 : 600));
  return { own, msg: { cloud: cloud && styleOf({ style, lang: b.lang, speed }), id: newId(), op: 'speak', parts, lang: b.lang, speed, steps, format }, chars, voices: [...new Set(turns.map((t) => t.voice))], text: turns.length > 1 ? turns.map((t) => `${t.speaker ? `${t.speaker}: ` : ''}${t.text}`).join('\n') : turns[0].text };
}
