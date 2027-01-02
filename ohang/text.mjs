// Text preparation: pure functions, no models.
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

const ONES = ['', 'bir', 'ikki', 'uch', 'toʻrt', 'besh', 'olti', 'yetti', 'sakkiz', 'toʻqqiz'], TENS = ['', 'oʻn', 'yigirma', 'oʻttiz', 'qirq', 'ellik', 'oltmish', 'yetmish', 'sakson', 'toʻqson'];
function uzCount(n) {
  if (!n) return 'nol';
  const out = [];
  for (const [size, name] of [[1e9, 'milliard'], [1e6, 'million'], [1e3, 'ming']]) { const k = Math.floor(n / size); if (k) out.push(size === 1e3 && k === 1 ? name : `${uzCount(k)} ${name}`); n %= size; }
  if (n >= 100) { const k = Math.floor(n / 100); out.push(k === 1 ? 'yuz' : `${ONES[k]} yuz`); n %= 100; }
  if (n >= 10) out.push(TENS[Math.floor(n / 10)]);
  if (n % 10) out.push(ONES[n % 10]);
  return out.join(' ');
}
/** Uzbek numbers in words, for voices that do not know how to read them: "5-yanvar" → "beshinchi yanvar". */
export function uzNumbers(text) {
  const th = (n) => { const w = uzCount(n); return w + (/[aeiou]$/.test(w) ? 'nchi' : 'inchi'); };
  return String(text).replace(/(?<=\d)[  ](?=\d{3}(?!\d))/g, '')
    .replace(/\b([01]?\d|2[0-3]):([0-5]\d)\b/g, (_, h, m) => `${uzCount(+h)}${+m ? ` ${uzCount(+m)}` : ''}`)
    .replace(/\b(\d{1,12})-(?=\p{L})/gu, (_, n) => `${th(+n)} `)
    .replace(/\b(\d{1,12})[.,](\d{1,3})\b/g, (_, a, b) => `${uzCount(+a)} butun ${b.length === 1 ? 'oʻndan' : b.length === 2 ? 'yuzdan' : 'mingdan'} ${uzCount(+b)}`)
    .replace(/\b(\d{1,12})\b/g, (_, n) => uzCount(+n)).replace(/ ?%/g, ' foiz');
}

/** Splits text into pieces the voice reads in one breath: [{ text, pause }] with the silence (seconds) after each piece. */
export function pieces(text, max = 220) {
  const out = [];
  for (const para of String(text).replace(/\r/g, '').split(/\n+/)) {
    const clean = para.replace(/\s+/g, ' ').trim();
    if (!/[\p{L}\p{N}]/u.test(clean)) continue; // nothing to say
    const sentences = [];
    for (const s of clean.split(/(?<=[.!?…。！？])\s+/)) {
      const last = sentences.at(-1);
      // very short sentences and abbreviations ("Dr.", "3.") stay with their neighbour
      if (last && (last.length < 22 || /(^|\s)(\p{Lu}\p{L}{0,3}|\d+)\.$/u.test(last)) && last.length + s.length < max) sentences[sentences.length - 1] = `${last} ${s}`;
      else sentences.push(s);
    }
    for (const s of sentences) out.push(...split(s, max).map((t) => ({ text: t, pause: 0.18 })), null);
    out.push('para');
  }
  const list = [];
  for (const p of out) {
    if (p === null) { if (list.length) list.at(-1).pause = 0.5; } else if (p === 'para') { if (list.length) list.at(-1).pause = 0.9; } else list.push(p);
  }
  if (list.length) list.at(-1).pause = 0;
  return list;
}

/** Joins neighbouring pieces of one voice up to `max(part)` characters: a cloud voice sounds best when it sees whole paragraphs. */
export function merge(parts, max = () => 600) {
  const out = [];
  for (const p of parts) {
    const last = out.at(-1);
    if (last && last.voice === p.voice && last.turn === p.turn && last.text.length + p.text.length < max(p)) { last.text += ` ${p.text}`; last.pause = p.pause; } else out.push({ ...p });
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
