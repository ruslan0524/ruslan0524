import test from 'node:test'; import assert from 'node:assert/strict';
import { plan } from '../text.mjs'; import { pronounce, uzbek } from '../uzbek.mjs';
const says = (list) => { for (const [from, to] of Object.entries(list)) assert.equal(uzbek(from), to); };
test('percent, decimals, big numbers, money', () => says({
  '15% chegirma': 'oʻn besh foiz chegirma', '15%dan koʻp': 'oʻn besh foizdan koʻp', '12,5 %': 'oʻn ikki butun oʻndan besh foiz',
  '1 250 000 soʻm': 'bir million ikki yuz ellik ming soʻm', '50.000 soʻm': 'ellik ming soʻm', '$1,5 mln': 'bir butun oʻndan besh million dollar', '100$': 'yuz dollar', '20 EUR': 'yigirma yevro',
}));
test('dates, years, clock', () => says({
  '2027-yil': 'ikki ming yigirma yettinchi yil', '2027 yilda': 'ikki ming yigirma yettinchi yilda', '2000 yil oldin': 'ikki ming yil oldin', '5 yil': 'besh yil',
  '05.01.2027': 'ikki ming yigirma yettinchi yil beshinchi yanvar', '5 yanvarda': 'beshinchi yanvarda', 'soat 18:30 da': 'soat oʻn sakkiz oʻttiz da', '09:05': 'toʻqqiz nol besh', 'XXI asr': 'yigirma birinchi asr',
}));
test('abbreviations, units, endings, phone', () => says({
  'olma va h.k. Keyin': 'olma va hokazo. Keyin', '20 kg. Keyin': 'yigirma kilogramm. Keyin', '-5°C': 'minus besh daraja', '90 km/soat': 'toʻqson kilometr soatiga', '15ta': 'oʻn beshta', '5-da': 'beshda', '3-sinf': 'uchinchi sinf', '10-15 ta': 'oʻn oʻn besh ta', '1/2': 'ikkidan bir', '24/7': 'yigirma toʻrt yetti', '№ 5 maktab': 'beshinchi maktab',
  '+998 90 123 05 67': 'toʻqqiz yuz toʻqson sakkiz, toʻqson, yuz yigirma uch, nol besh, oltmish yetti', 'Hayrli kun': 'Xayrli kun', "O'zbek san'ati": 'Oʻzbek sanʼati',
}));
test('pronunciation list', () => {
  const list = [['iphone', 'ayfon'], ['AI', 'ey-ay'], ["o'rni", 'joyi'], ['', 'x'], ['C++', 'si plyus plyus']];
  assert.equal(pronounce('iPhone va iPhoneda, AI bilan Aida; uning o‘rni. C++ tili', list), 'ayfon va ayfonda, ey-ay bilan Aida; uning joyi. si plyus plyus tili');
});
test('a 50 000 letter script: no chunk too long, nothing lost, sentences whole', () => {
  const s = 'Bu oddiy gap boʻlib, unda 15% degan son ham bor. ', text = `${s.repeat(8).trim()}\n\n`.repeat(128), c = plan([{ text, voice: 'x' }], { lang: 'uz' });
  assert.ok(text.length > 49000 && c.length > 100); assert.ok(c.every((x) => x.say.length <= 450 && x.text.endsWith('.')));
  assert.equal(c.map((x) => x.text).join('').replace(/\s/g, ''), text.replace(/\s/g, ''));
});
