// Text preparation: pure functions, no models.
import { pronounce, uzbek } from './uzbek.mjs';
export const LANGS = ['de', 'en', 'ru', 'tr', 'ar', 'bg', 'cs', 'da', 'el', 'es', 'et', 'fi', 'fr', 'hi', 'hr', 'hu', 'id', 'it', 'ja', 'ko', 'lt', 'lv', 'nl', 'pl', 'pt', 'ro', 'sk', 'sl', 'sv', 'uk', 'vi'];
// How fast each voice reads by itself, evened out; 0.88 because all of them hurry at their own speed.
const TEMPO = { F1: 1.05, F2: 1, F3: 1.07, F4: 0.92, F5: 1.02, M1: 1.05, M2: 1.03, M3: 0.88, M4: 1, M5: 1.05 };
export const VOICES = [
  ['F1', 'Lola'], ['F2', 'Nargis'], ['F3', 'Zilola'], ['F4', 'Anora'], ['F5', 'Sevara'],
  ['M1', 'Temur'], ['M2', 'Jasur'], ['M3', 'Bobur'], ['M4', 'Sardor'], ['M5', 'Aziz'],
].map(([id, name], sid) => ({ id, name, sid, tempo: 0.88 * TEMPO[id], gender: id[0] === 'F' ? 'ayol' : 'erkak' }));

/** Notations the voice reads wrongly, written the way they are said. */
export function sayable(text, lang) {
  let t = String(text).replace(/[„“”«»]/g, '"');
  if (lang === 'de') {
    t = t.replace(/\b(\d{1,2})[.:](\d{2}) Uhr\b/g, (_, h, m) => `${+h === 1 ? 'ein' : +h} Uhr${+m ? ` ${+m}` : ''}`)
      .replace(/\bz\. ?B\./g, 'zum Beispiel').replace(/\bd\. ?h\./g, 'das heißt').replace(/\busw\./g, 'und so weiter').replace(/\bDr\./g, 'Doktor').replace(/\bNr\./g, 'Nummer');
  }
  return t;
}

/** A pause written in the script: [pauza 1s], [pauza 0,5] or just [pauza] for one second. */
const PAUSE = /\[pauza(?:\s+(\d+(?:[.,]\d+)?)\s*(?:s|soniya)?)?\]/gi;
export const withoutPauses = (text) => String(text).replace(PAUSE, ' ');
/** Changes the words of a text and leaves the written pauses alone. */
export const aroundPauses = (text, f) => { let at = 0, out = ''; for (const m of String(text).matchAll(PAUSE)) { out += f(text.slice(at, m.index)) + m[0]; at = m.index + m[0].length; } return out + f(text.slice(at)); };
const seconds = (v) => Math.min(10, Math.max(0.1, v ? Number(v.replace(',', '.')) : 1));

/** Splits text into pieces the voice reads in one breath: [{ text, pause }] with the silence (seconds) after each piece; gap is there when the user wrote that pause. */
export function pieces(text, max = 220) {
  const out = [];
  for (const [para, gap] of String(text).replace(/\r/g, '').split(/\n+/).flatMap((line) => { const m = line.split(PAUSE); return m.flatMap((s, i) => (i % 2 ? [] : [[s, i + 1 < m.length ? seconds(m[i + 1]) : 0]])); })) {
    const clean = para.replace(/\s+/g, ' ').trim();
    if (!/[\p{L}\p{N}]/u.test(clean)) { if (gap && out.length) out.push(gap); continue; } // nothing to say
    const sentences = [];
    for (const s of clean.split(/(?<=[.!?…。！？])\s+/)) {
      const last = sentences.at(-1);
      // very short sentences and abbreviations ("Dr.", "3.") stay with their neighbour
      if (last && (last.length < 22 || /(^|\s)(\p{Lu}\p{L}{0,3}|\d+)\.$/u.test(last)) && last.length + s.length < max) sentences[sentences.length - 1] = `${last} ${s}`;
      else sentences.push(s);
    }
    for (const s of sentences) out.push(...split(s, max).map((t) => ({ text: t, pause: 0.18 })), null);
    out.push('para'); if (gap) out.push(gap);
  }
  const list = [];
  for (const p of out) {
    if (p === null) { if (list.length) list.at(-1).pause = 0.5; } else if (p === 'para') { if (list.length) list.at(-1).pause = 0.9; } else if (typeof p === 'number') list.at(-1).pause = list.at(-1).gap = Math.min(10, (list.at(-1).gap ?? 0) + p); else list.push(p);
  }
  if (list.length) list.at(-1).pause = 0;
  return list;
}

/** Joins neighbouring pieces of one voice up to `max(part)` characters: a cloud voice sounds best when it sees whole paragraphs. */
export function merge(parts, max = () => 600) {
  const out = [];
  for (const p of parts) {
    const last = out.at(-1);
    if (last && !last.gap && last.voice === p.voice && last.turn === p.turn && last.text.length + p.text.length < max(p)) { last.text += ` ${p.text}`; last.pause = p.pause; } else out.push({ ...p });
  }
  return out;
}

function split(s, max) {
  if (s.length <= max) return [s];
  const win = s.slice(0, max);
  let cut = Math.max(win.lastIndexOf(', '), win.lastIndexOf('; '), win.lastIndexOf(': ')) + 1;
  if (cut < max * 0.4) cut = win.lastIndexOf(' ');
  if (cut <= 0) cut = max;
  return [s.slice(0, cut).trim(), ...split(s.slice(cut).trim(), max)];
}

/** "Anna: Hallo!" lines → turns. Lines without a name continue the turn before. */
export function parseDialogue(text) {
  const turns = [];
  for (const line of String(text).split(/\n/)) {
    const t = line.trim();
    if (!t) continue;
    const m = /^([\p{L}\p{N}][\p{L}\p{N} .'’ʻʼ-]{0,29}):\s+(.+)$/u.exec(t);
    if (m) turns.push({ speaker: m[1].trim(), text: m[2] });
    else if (turns.length) turns.at(-1).text += ` ${t}`;
    else turns.push({ speaker: '1', text: t });
  }
  return turns;
}

const stamp = (s, sep) => {
  const ms = Math.max(0, Math.round(s * 1000)), p = (n, l = 2) => String(n).padStart(l, '0');
  return `${p(Math.floor(ms / 3600000))}:${p(Math.floor(ms / 60000) % 60)}:${p(Math.floor(ms / 1000) % 60)}${sep}${p(ms % 1000, 3)}`;
};
export const toSrt = (segs) => segs.map((s, i) => `${i + 1}\n${stamp(s.start, ',')} --> ${stamp(s.end, ',')}\n${s.text}\n`).join('\n');

const END = { 0.18: 'c', 0.5: 's', 0.9: 'p' };
/** What the voice will be given: the user's pronunciation list first, then numbers and abbreviations in words. */
export const spoken = (text, lang, dict = []) => { const t = sayable(pronounce(text, dict), lang); return lang === 'uz' ? uzbek(t) : t; };
/**
 * A whole script → chunks that are made one request each: [{ text, say, voice, speaker, bits: [{ text, say, end }] }].
 * Never cut inside a sentence unless it is longer than 220 letters; a new paragraph starts a new chunk once the chunk is worth a request, a written pause always does: that makes it exact.
 * turns: [{ text, voice, speaker }], max: letters per chunk for a voice.
 */
export function plan(turns, { lang, dict, max = () => 450 }) {
  const out = [];
  for (const t of turns) {
    const list = pieces(t.text), limit = max(t.voice); let c;
    for (const p of list) {
      const bit = { text: p.text, say: spoken(p.text, lang, dict), end: p.gap ?? END[p.pause] ?? 't' }, before = c?.bits.at(-1);
      if (!c || typeof before.end === 'number' || c.say.length + bit.say.length + 1 > limit || (before.end === 'p' && c.say.length > limit * 0.35)) out.push(c = { text: bit.text, say: bit.say, voice: t.voice, ...(t.speaker && { speaker: t.speaker }), bits: [bit] });
      else { c.text += ` ${bit.text}`; c.say += `${before.end === 'p' && !/[.!?…:,;]["”»)]?$/.test(c.say) ? '.' : ''} ${bit.say}`; c.bits.push(bit); }
    }
  }
  return out;
}
