// Sound handling shared by the computer and the phone version: no Node, no models.
import { Mp3Encoder } from '@breezystack/lamejs';
import { toInt16, wav } from './wave.mjs';

/** Silence at both ends is cut, loudness is evened out so that all voices sound equally loud. */
export function tidy(x, rate) {
  let a = 0, b = x.length - 1;
  while (a < b && Math.abs(x[a]) < 0.01) a++;
  while (b > a && Math.abs(x[b]) < 0.01) b--;
  if (b - a < rate * 0.05) return null;
  const y = x.slice(Math.max(0, a - Math.floor(rate * 0.04)), Math.min(x.length, b + Math.floor(rate * 0.08)));
  let e = 0, n = 0;
  for (const v of y) if (Math.abs(v) > 0.01) { e += v * v; n++; }
  const g = 0.11 / Math.max(1e-4, Math.sqrt(e / Math.max(1, n)));
  for (let i = 0; i < y.length; i++) { const v = y[i] * g; y[i] = Math.abs(v) > 0.8 ? Math.sign(v) * (0.8 + 0.18 * Math.tanh((Math.abs(v) - 0.8) / 0.18)) : v; }
  return y;
}
function join(list) { const out = new Uint8Array(list.reduce((s, c) => s + c.length, 0)); let at = 0; for (const c of list) { out.set(c, at); at += c.length; } return out; }
/** MP3 made bit by bit, so that an hour of speech never sits in memory as a whole. */
export function mp3Writer(rate) {
  const enc = new Mp3Encoder(1, rate, rate >= 32000 ? 128 : 96); let rest = new Int16Array(0);
  const put = (pcm) => { const out = []; for (let i = 0; i < pcm.length; i += 1152) { const c = enc.encodeBuffer(pcm.subarray(i, i + 1152)); if (c.length) out.push(new Uint8Array(c)); } return out; };
  return {
    add(samples) { const pcm = toInt16(samples), all = new Int16Array(rest.length + pcm.length); all.set(rest); all.set(pcm, rest.length); const whole = all.length - (all.length % 1152); rest = all.slice(whole); return put(all.subarray(0, whole)); },
    end() { return [...put(rest), new Uint8Array(enc.flush())]; },
  };
}
function mp3(pcm, rate) {
  const enc = new Mp3Encoder(1, rate, rate >= 32000 ? 128 : 96), out = [];
  for (let i = 0; i < pcm.length; i += 1152) { const c = enc.encodeBuffer(pcm.subarray(i, i + 1152)); if (c.length) out.push(new Uint8Array(c)); }
  out.push(new Uint8Array(enc.flush()));
  return join(out);
}
function resample(x, from, to) {
  if (from === to) return x;
  const out = new Float32Array(Math.floor((x.length * to) / from));
  for (let i = 0; i < out.length; i++) { const at = (i * from) / to, k = Math.floor(at); out[i] = x[k] + ((x[k + 1] ?? x[k]) - x[k]) * (at - k); }
  return out;
}
/** Recordings made elsewhere: [{ rate, samples, pause }]. Different services use different rates; the highest one wins. */
export function encode({ clips, format }) {
  const rate = Math.max(...clips.map((c) => c.rate));
  return pack(clips.flatMap((c) => { const y = tidy(c.samples, c.rate); return y ? [resample(y, c.rate, rate), new Float32Array(Math.round(rate * c.pause))] : []; }), rate, format);
}
export function pack(chunks, rate, format) {
  const all = new Float32Array(chunks.reduce((s, c) => s + c.length, 0));
  let at = 0; for (const c of chunks) { all.set(c, at); at += c.length; }
  if (!all.length) throw new Error('Ovoz chiqmadi. Matnni oʻzgartirib koʻring.');
  return { audio: format === 'wav' ? wav(all, rate) : mp3(toInt16(all), rate), seconds: all.length / rate };
}
