import test from 'node:test'; import assert from 'node:assert/strict';
import { cues, finish, loudness, stretch, trim } from '../mix.mjs'; import { mp3Writer } from '../audio.mjs';
const R = 24000, tone = (sec, amp = 0.2, hz = 220) => Float32Array.from({ length: Math.round(sec * R) }, (_, i) => amp * Math.sin((2 * Math.PI * hz * i) / R)), gap = (sec) => new Float32Array(Math.round(sec * R));
const join = (...l) => { const o = new Float32Array(l.reduce((s, c) => s + c.length, 0)); let at = 0; for (const c of l) { o.set(c, at); at += c.length; } return o; };
const near = (a, b, d) => assert.ok(Math.abs(a - b) <= d, `${a} is not near ${b}`);
test('silence at both ends goes, the middle stays', () => near(trim(join(gap(1), tone(1), gap(0.5), tone(1), gap(2)), R).length / R, 2.64, 0.03));
test('speed changes the length, not the pitch', () => { for (const q of [0.8, 1.3]) { const y = stretch(tone(3), R, q); near(y.length / R, 3 / q, 0.01); let z = 0; for (let i = 1; i < y.length; i++) if (y[i - 1] < 0 && y[i] >= 0) z++; near(z / (y.length / R), 220, 2); } });
test('quiet and loud recordings end up equally loud, without clipping', () => { for (const a of [0.02, 0.9]) { const y = finish(tone(2, a), R, [{ text: 'a', say: 'a', end: 's' }]).samples; near(loudness(y, R), -16, 0.3); assert.ok(y.every((v) => Math.abs(v) <= 0.89)); } });
test('sentence times follow real silences and the wanted pause', () => {
  const bits = [{ text: 'Bir.', say: 'x'.repeat(20), end: 's' }, { text: 'Ikki.', say: 'x'.repeat(33), end: 'p' }, { text: 'Uch.', say: 'x'.repeat(10), end: 's' }], x = join(tone(2), gap(0.4), tone(3), gap(0.5), tone(1));
  const m = finish(x, R, bits, { cut: false }).marks; for (const [i, [a, b]] of [[0, 2], [2.4, 5.4], [5.9, 6.9]].entries()) { near(m[i].start, a, 0.03); near(m[i].end, b, 0.03); }
  const p = finish(x, R, bits, { cut: false, pause: 1 }).marks; near(p[1].start - p[0].end, 1, 0.03); near(p[2].start - p[1].end, 1.4, 0.03);
});
test('subtitles: two lines of 42 letters, times without holes', () => { const c = cues([{ start: 1, end: 9, text: 'soʻz '.repeat(50).trim() }]); assert.ok(c.length > 2 && c.every((x) => x.text.split('\n').length <= 2 && x.text.split('\n').every((l) => l.length <= 42))); assert.equal(c[0].start, 1); near(c.at(-1).end, 9, 1e-6); });
test('MP3 written in pieces', () => { const w = mp3Writer(R), n = [...w.add(tone(0.7)), ...w.add(tone(0.31)), ...w.end()].reduce((s, c) => s + c.length, 0); near(n / 12000, 1.05, 0.12); });
