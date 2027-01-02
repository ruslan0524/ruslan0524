// Uzbek text written the way it is said: numbers, dates, years, percent, money, units, abbreviations. Pure functions.
const ONES = ['', 'bir', 'ikki', 'uch', 'toʻrt', 'besh', 'olti', 'yetti', 'sakkiz', 'toʻqqiz'], TENS = ['', 'oʻn', 'yigirma', 'oʻttiz', 'qirq', 'ellik', 'oltmish', 'yetmish', 'sakson', 'toʻqson'];
const MONTHS = ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr'];
const MONEY = { $: 'dollar', USD: 'dollar', '€': 'yevro', EUR: 'yevro', '£': 'funt', '₽': 'rubl', RUB: 'rubl', UZS: 'soʻm' };
const UNITS = { 'km/soat': 'kilometr soatiga', km: 'kilometr', m: 'metr', sm: 'santimetr', mm: 'millimetr', 'm²': 'kvadrat metr', kg: 'kilogramm', gr: 'gramm', g: 'gramm', l: 'litr', ml: 'millilitr', '°C': 'daraja', '°': 'daraja', min: 'daqiqa', daq: 'daqiqa', sek: 'soniya', GB: 'gigabayt', MB: 'megabayt', kVt: 'kilovatt' };
const SHORT = [
  ['mln\\.?', 'million'], ['mlrd\\.?', 'milliard'], ['trln\\.?', 'trillion'],
  ['mas\\.', 'masalan'], ['tel\\.', 'telefon'], ['prof\\.', 'professor'], ['akad\\.', 'akademik'], ['koʻch\\.', 'koʻchasi'], ['t/r', 'tartib raqami'],
].map(([from, to]) => [new RegExp(`(?<![\\p{L}\\p{N}])${from}(?!\\p{L})`, 'giu'), to]);

/** 1999 → "ming toʻqqiz yuz toʻqson toʻqqiz" */
export function count(n) {
  if (!n) return 'nol';
  const out = [];
  for (const [size, name] of [[1e9, 'milliard'], [1e6, 'million'], [1e3, 'ming']]) { const k = Math.floor(n / size); if (k) out.push(size === 1e3 && k === 1 ? name : `${count(k)} ${name}`); n %= size; }
  if (n >= 100) { const k = Math.floor(n / 100); out.push(k === 1 ? 'yuz' : `${ONES[k]} yuz`); n %= 100; }
  if (n >= 10) out.push(TENS[Math.floor(n / 10)]);
  if (n % 10) out.push(ONES[n % 10]);
  return out.join(' ');
}
/** 5 → "beshinchi" */
export const nth = (n) => { const w = count(n); return w + (/[aeiou]$/.test(w) ? 'nchi' : 'inchi'); };
const padded = (s) => `${s[0] === '0' && s.length > 1 ? 'nol ' : ''}${count(+s)}`; // "05" in a clock time or a phone number
const roman = (s) => [...s].reduce((sum, c, i) => { const v = { I: 1, V: 5, X: 10, L: 50 }, a = v[c], b = v[s[i + 1]] ?? 0; return sum + (a < b ? -a : a); }, 0);

export function uzbek(text) {
  const date = (y, m, d) => `${nth(+y)} yil ${nth(+d)} ${MONTHS[m - 1]}`;
  let t = String(text)
    .replace(/([oOgG])[ʻʼ'`´‘’]/g, '$1ʻ').replace(/(?<=\p{L})['`´‘’](?=\p{L})/gu, 'ʼ')
    .replace(/(?<!\p{L})([hH])(?=ayrli)/gu, (h) => (h === 'H' ? 'X' : 'x')) // a common slip: "Hayrli" for "Xayrli"
    .replace(/(?<!\d)\+?998[ -]?\(?(\d{2})\)?[ -]?(\d{3})[ -]?(\d{2})[ -]?(\d{2})(?!\d)/g, (_, ...p) => `${count(998)}, ${p.slice(0, 4).map(padded).join(', ')}`)
    .replace(/(?<!\d)(0?[1-9]|[12]\d|3[01])\.(0?[1-9]|1[0-2])\.((?:19|20)\d\d)(?!\d)(?:[ -]?y(?:il)?(?!\p{L})\.?)?/gu, (_, d, m, y) => date(y, m, d))
    .replace(/(?<!\d)((?:19|20)\d\d)-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])(?!\d)/g, (_, y, m, d) => date(y, m, d))
    .replace(/(?<![\d.,])\d{1,3}(?:[ \u00a0\u2009\u202f]\d{3})+(?!\d)/g, (n) => n.replace(/\D/g, ''))
    .replace(/(?<![\d.,])\d{1,3}(?:\.\d{3})+(?![\d.]\d?)/g, (n) => n.replace(/\D/g, ''));
  const closes = (word) => (hit, ...a) => { const s = a.at(-1), rest = s.slice(a.at(-2) + hit.length); return /^\s*$|^\s+\p{Lu}/u.test(rest) ? `${word}.` : word; }; // the dot also ended the sentence
  t = t.replace(/(?<!\p{L})h\. ?k\./gu, closes('hokazo')).replace(/(?<!\p{L})va b\.(?!\p{L})/gu, closes('va boshqalar'));
  for (const [from, to] of SHORT) t = t.replace(from, to);
  const units = Object.keys(UNITS).sort((a, b) => b.length - a.length).join('|');
  const speak = (_, n) => count(+n);
  return t
    .replace(/(?<![\p{L}\d])([IVXL]+)[- ](?=(?:asr|bob|qism|jild|chorak|jahon)(?!\p{Lu}))/gu, (_, r) => `${nth(roman(r))} `)
    .replace(/(?<![\d:])([01]?\d|2[0-3]):([0-5]\d)(?![\d:])/g, (_, h, m) => `${count(+h)}${+m ? ` ${padded(m)}` : ''}`)
    .replace(/([$€£₽]) ?(\d+(?:[.,]\d+)?)( (?:ming|million|milliard|trillion)(?!\p{L}))?/gu, (_, c, n, big = '') => `${n}${big} ${MONEY[c]}`)
    .replace(/(?<=\d(?: (?:ming|million|milliard|trillion))?) ?([$€£₽]|(?:USD|EUR|RUB|UZS)(?!\p{L}))/gu, (_, c) => ` ${MONEY[c]}`)
    .replace(/(?<=\d) ?%-?(?=\p{L})/gu, ' foiz').replace(/(?<=\d) ?%/g, ' foiz').replace(/ ?& ?/g, ' va ')
    .replace(new RegExp(`(?<=\\d) ?(${units})(?![\\p{L}\\d])`, 'gu'), (_, u) => ` ${UNITS[u]}`)
    .replace(/№ ?(\d{1,12})(?= \p{L})/gu, (_, n) => nth(+n)).replace(/№ ?(\d{1,12})/g, (_, n) => `${nth(+n)} raqam`)
    .replace(/(?<![\p{L}\d])[-−](?=\d)/gu, 'minus ')
    .replace(/(?<![\d/])(\d{1,3})\/(\d{1,3})(?![\d/])/g, (_, a, b) => (+a < +b ? `${count(+b)}dan ${count(+a)}` : `${a} ${b}`))
    .replace(/(?<=\d)[–—-](?=\d)/g, ' ') // 10-15 ta → oʻn oʻn besh ta
    .replace(/(?<!\d)((?:1[5-9]|20)\d\d)[- ]?y\.(?!\p{L})/gu, (_, n) => `${nth(+n)} yil`)
    .replace(/(?<!\d)((?:1[5-9]|20)\d\d) (?=yil(?!lik)\p{L}*(?! (?:oldin|avval|davomida|ichida|muqaddam))(?!\p{L}))/gu, (_, n) => `${nth(+n)} `)
    .replace(new RegExp(`(?<!\\d)(\\d{1,2})[- ](?=(?:${MONTHS.join('|')}))`, 'gi'), (_, n) => `${nth(+n)} `)
    .replace(/(\d{1,12})-(?:i?nchi|chi)(?!\p{L})/gu, (_, n) => nth(+n))
    .replace(/(\d{1,12})-(?=(?:da|dan|ga|ni|ning|gacha|dagi)(?!\p{L}))/gu, speak)
    .replace(/(?<!\d)(\d{1,12})-(?=\p{L})/gu, (_, n) => `${nth(+n)} `)
    .replace(/(?<!\d)(\d{1,12})[.,](\d{1,3})(?!\d)/g, (_, a, b) => `${count(+a)} butun ${['oʻndan', 'yuzdan', 'mingdan'][b.length - 1]} ${count(+b)}`)
    .replace(/(?<=\p{L})(?=\d)/gu, ' ').replace(/(?<!\d)(\d{1,12})(?!\d)/g, speak).replace(/\d+/g, (n) => [...n].map((c) => count(+c)).join(' '))
    .replace(/[^\S\n]{2,}/g, ' ');
}

const flat = (s) => s.toLowerCase().replace(/[ʻʼ'`´‘’]/g, 'ʼ');
const ENDING = '(?:lar)?(?:im|ing|imiz|ingiz|i|si)?(?:ning|ni|ga|ka|qa|da|dan|dagi|gacha|dek|cha)?';
/** The user's own list: [["iPhone", "ayfon"], …]. Whole words, also with Uzbek endings (iPhoneda → ayfonda). "AI" in capitals leaves "Aida" alone. */
export function pronounce(text, list) {
  const rules = list.filter(([from, to]) => from?.trim() && to?.trim()).map(([from, to]) => [from.trim(), to.trim()]).sort((a, b) => b[0].length - a[0].length);
  if (!rules.length) return String(text);
  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\/-]/g, '\\$&').replace(/[ʻʼ'`´‘’]/g, "[ʻʼ'`´‘’]").replace(/\s+/g, '\\s+');
  const strict = (s) => s.length > 1 && s === s.toUpperCase() && s !== s.toLowerCase();
  const any = new RegExp(`(?<![\\p{L}\\p{N}])(${rules.map(([f]) => esc(f)).join('|')})(?=-?${ENDING}(?![\\p{L}\\p{N}]))`, 'giu');
  return String(text).replace(any, (hit) => { const r = rules.find(([f]) => (strict(f) ? f === hit : flat(f).replace(/\s+/g, ' ') === flat(hit).replace(/\s+/g, ' '))); return r ? r[1] : hit; });
}
