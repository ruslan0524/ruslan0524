import test from 'node:test'; import assert from 'node:assert/strict';
import { aroundPauses, parseDialogue, pieces, plan, sayable, toSrt, withoutPauses } from '../text.mjs';
test('nothing is lost when long text is cut', () => {
  const src = `${'Das ist ein Satz, der lang ist und viele Wörter hat '.repeat(30)}. ${'x'.repeat(700)} Ende!`;
  const p = pieces(src);
  assert.ok(p.every((x) => x.text.length <= 220 && x.text));
  assert.equal(p.map((x) => x.text).join('').replace(/\s/g, ''), src.replace(/\s/g, ''));
});
test('pauses: none at the end, longer between paragraphs', () => {
  const p = pieces('Der erste Absatz ist hier zu Ende.\n\nDer zweite Absatz kommt danach. Und hier folgt noch ein Satz.');
  assert.deepEqual(p.map((x) => x.pause), [0.9, 0.5, 0]);
});
test('empty and symbol-only text gives nothing', () => { assert.deepEqual(pieces(' \n--- \n!!'), []); });
test('abbreviations do not end a sentence', () => { assert.equal(pieces('Wir gehen heute zusammen mit Frau und Herrn Dr. Weber ins Kino in der Stadt.').length, 1); });
test('German clock times', () => {
  assert.equal(sayable('um 8:30 Uhr, 18.00 Uhr, 1:05 Uhr', 'de'), 'um 8 Uhr 30, 18 Uhr, ein Uhr 5');
  assert.equal(sayable('at 8:30 Uhr', 'en'), 'at 8:30 Uhr');
});
test('dialogue lines', () => {
  assert.deepEqual(parseDialogue('Anna: Hallo!\nnoch etwas\nHerr Weber: Um 8: gut\n\nOʻgʻil: Ja'), [{ speaker: 'Anna', text: 'Hallo! noch etwas' }, { speaker: 'Herr Weber', text: 'Um 8: gut' }, { speaker: 'Oʻgʻil', text: 'Ja' }]);
  assert.deepEqual(parseDialogue('Hallo'), [{ speaker: '1', text: 'Hallo' }]);
});
test('srt', () => { assert.equal(toSrt([{ start: 0, end: 61.5, text: 'a' }]), '1\n00:00:00,000 --> 00:01:01,500\na\n'); });
test('a pause written in the script: exact, not read aloud, not in the subtitles', () => {
  const p = plan([{ text: 'Birinchi gap. [pauza 1,5s] Ikkinchi gap.\n[pauza]\nUchinchi gap 2 [qavs]. [pauza 99]', voice: 'a' }], { lang: 'uz' });
  assert.deepEqual(p.map((c) => [c.text, c.bits.at(-1).end]), [['Birinchi gap.', 1.5], ['Ikkinchi gap.', 1], ['Uchinchi gap 2 [qavs].', 10]]); assert.match(p[2].say, /ikki/);
  assert.equal(pieces('[pauza] A bor.').length, 1); assert.equal(withoutPauses('a [pauza 2] b').split(/\s+/).length, 2);
  assert.equal(aroundPauses('1 [pauza 1s] 2', (s) => s.replace(/\d/g, 'x')), 'x [pauza 1s] x');
});
