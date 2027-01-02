// Finishing of recorded speech: trimming, speed, pauses, loudness, subtitle times. Pure functions on Float32Array, mono.
const rms = (x, a, b) => { let e = 0; for (let i = a; i < b; i++) e += x[i] * x[i]; return Math.sqrt(e / Math.max(1, b - a)); };
/** Loudness of every 10 ms, and the level below which it counts as silence. */
function frames(x, rate) {
  const w = Math.round(rate / 100), f = Array.from({ length: Math.ceil(x.length / w) }, (_, i) => rms(x, i * w, Math.min(x.length, (i + 1) * w)));
  return { w, f, quiet: Math.max(0.002, 0.05 * ([...f].sort((a, b) => a - b)[Math.floor(f.length * 0.95)] ?? 0)) };
}

/** Cuts the silence at both ends, leaving a breath so that no soft consonant is lost. */
export function trim(x, rate) {
  const { w, f, quiet } = frames(x, rate), a = f.findIndex((v) => v > quiet), b = f.findLastIndex((v) => v > quiet);
  return a < 0 ? x : x.slice(Math.max(0, a * w - Math.round(rate * 0.04)), Math.min(x.length, (b + 1) * w + Math.round(rate * 0.1)));
}

/** Faster (ratio > 1) or slower without changing the pitch (WSOLA): overlapping slices are laid closer or wider, each moved to where the waves fit. */
export function stretch(x, rate, ratio) {
  const hop = Math.round(rate * 0.018), N = hop * 2, seek = Math.round(rate * 0.011);
  if (Math.abs(ratio - 1) < 0.01 || x.length < N * 3) return x;
  const total = Math.round(x.length / ratio), y = new Float32Array(total + N), win = Float32Array.from({ length: N }, (_, i) => 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / N));
  const at = (i) => (i >= 0 && i < x.length ? x[i] : 0);
  for (let i = 0; i < hop; i++) y[i] = at(i) * (1 - win[i]); // the first half window has nothing to overlap with
  for (let out = 0, last = 0, first = true; out < total; out += hop, first = false) {
    const want = Math.round(out * ratio); let best = want;
    if (!first) {
      const next = last + hop, score = (from, step) => { let c = 0, e = 1e-9; for (let j = 0; j < hop; j += step) { const v = at(from + j); c += v * at(next + j); e += v * v; } return c / Math.sqrt(e); };
      let top = -Infinity; for (let d = -seek; d <= seek; d += 4) { const s = score(want + d, 4); if (s > top) { top = s; best = want + d; } }
      const near = best; top = -Infinity; for (let d = -3; d <= 3; d++) { const s = score(near + d, 2); if (s > top) { top = s; best = near + d; } }
    }
    for (let i = 0; i < N; i++) y[out + i] += at(best + i) * win[i];
    last = best;
  }
  return y.slice(0, total);
}

/** Loudness in LUFS (ITU-R BS.1770, one channel). */
export function loudness(x, rate) {
  const filter = (input, [b0, b1, b2, a1, a2]) => { const y = new Float32Array(input.length); let x1 = 0, x2 = 0, y1 = 0, y2 = 0; for (let i = 0; i < y.length; i++) { const v = input[i], r = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = v; y2 = y1; y1 = r; y[i] = r; } return y; };
  const shelf = () => { const K = Math.tan((Math.PI * 1681.974450955533) / rate), Q = 0.7071752369554196, V = 10 ** (3.999843853973347 / 20), B = V ** 0.4996667741545416, d = 1 + K / Q + K * K; return [(V + (B * K) / Q + K * K) / d, (2 * (K * K - V)) / d, (V - (B * K) / Q + K * K) / d, (2 * (K * K - 1)) / d, (1 - K / Q + K * K) / d]; };
  const pass = () => { const K = Math.tan((Math.PI * 38.13547087602444) / rate), Q = 0.5003270373238773, d = 1 + K / Q + K * K; return [1, -2, 1, (2 * (K * K - 1)) / d, (1 - K / Q + K * K) / d]; };
  const y = filter(filter(x, shelf()), pass()), size = Math.min(y.length, Math.round(rate * 0.4)), step = Math.max(1, Math.round(rate * 0.1)), e = [];
  for (let i = 0; i + size <= y.length; i += step) e.push(rms(y, i, i + size) ** 2);
  const db = (v) => -0.691 + 10 * Math.log10(Math.max(1e-12, v)), mean = (l) => l.reduce((s, v) => s + v, 0) / Math.max(1, l.length);
  const heard = e.filter((v) => db(v) > -70), gate = db(mean(heard)) - 10;
  return heard.length ? db(mean(heard.filter((v) => db(v) > gate))) : -Infinity;
}
/** Brings speech to the loudness social networks expect, peaks held below -1 dB. */
export function level(x, rate, target = -16) {
  const now = loudness(x, rate); if (now === -Infinity) return x;
  const gain = 10 ** (Math.min(24, target - now) / 20), ceiling = 0.88, w = Math.max(1, Math.round(rate / 500)), n = Math.ceil(x.length / w) + 1;
  const need = Array.from({ length: n }, (_, i) => { let p = 0; for (let j = i * w; j < Math.min(x.length, (i + 1) * w); j++) p = Math.max(p, Math.abs(x[j]) * gain); return p > ceiling ? ceiling / p : 1; });
  const held = need.map((_, i) => Math.min(...need.slice(Math.max(0, i - 4), i + 5))), soft = held.map((_, i) => { const s = held.slice(Math.max(0, i - 3), i + 4); return Math.min(held[i] + 0, s.reduce((a, b) => a + b, 0) / s.length); });
  return x.map((v, i) => { const k = Math.floor(i / w), t = (i - k * w) / w; return v * gain * Math.min(soft[k] + (soft[Math.min(n - 1, k + 1)] - soft[k]) * t, need[k]); });
}

/** Where one sentence ends and the next begins: real silences closest to the places expected from the sentence lengths. → [{ from, to, real }] in samples */
export function boundaries(x, rate, weights) {
  const k = weights.length - 1; if (k < 1) return [];
  const { w, f, quiet } = frames(x, rate), sum = weights.reduce((a, b) => a + b, 0), spots = [];
  for (let i = 0, run = 0; i <= f.length; i++) { if (i < f.length && f[i] <= quiet) run++; else { if (run >= 9 && i - run > 0 && i < f.length) spots.push({ from: (i - run) * w, to: i * w, real: true }); run = 0; } }
  let acc = 0; const want = weights.slice(0, k).map((v) => { acc += v; return (acc / sum) * x.length; }), spread = Math.max(rate * 0.5, x.length * 0.05);
  const all = [...spots, ...want.map((at) => ({ from: Math.round(at), to: Math.round(at), real: false }))].sort((a, b) => a.from + a.to - b.from - b.to), mid = (s) => (s.from + s.to) / 2;
  const cost = (i, s) => ((mid(s) - want[i]) / spread) ** 2 + (s.real ? -5 * Math.min(0.8, (s.to - s.from) / rate) : 4);
  // best[i][j]: boundary i sits on spot j, everything before in order
  const best = [], from = [];
  for (let i = 0; i < k; i++) {
    best.push([]); from.push([]); let low = i ? Infinity : 0, who = -1;
    for (let j = 0; j < all.length; j++) { best[i][j] = low + cost(i, all[j]); from[i][j] = who; if (i && best[i - 1][j] < low) { low = best[i - 1][j]; who = j; } }
  }
  let j = best[k - 1].indexOf(Math.min(...best[k - 1])); const out = [];
  for (let i = k - 1; i >= 0; i--) { out.unshift(all[j]); j = from[i][j]; }
  return out;
}

/** One recorded chunk made ready. bits: [{ text, say, end }]; end: 's' sentence, 'p' paragraph, 't' change of speaker, 'c' cut inside a long sentence. → { samples, marks: [{ start, end, text }] in seconds } */
export function finish(input, rate, bits, { speed = 1, pause = 0, cut = true, even = true } = {}) {
  let x = cut ? trim(input, rate) : input; x = stretch(x, rate, speed);
  const gaps = boundaries(x, rate, bits.map((b) => Math.max(1, b.say.length)));
  const out = [], marks = []; let len = 0, at = 0; const add = (p) => { out.push(p); len += p.length; };
  gaps.forEach((g, i) => {
    const size = g.to - g.from, goal = Math.round(rate * silence(bits[i].end, pause)), change = pause && g.real && bits[i].end !== 'c', keepIn = change ? Math.min(size, goal) : size, half = Math.floor(keepIn / 2);
    add(x.slice(at, g.from + half)); marks.push({ end: (len - half) / rate });
    if (change && goal > size) add(new Float32Array(goal - size));
    at = g.to - (keepIn - half); marks[i].next = (len + keepIn - half) / rate;
  });
  add(x.slice(at)); marks.push({ end: len / rate });
  const y = new Float32Array(len); let p = 0; for (const c of out) { y.set(c, p); p += c.length; }
  return { samples: even ? level(y, rate) : y, marks: bits.map((b, i) => ({ start: i ? marks[i - 1].next : 0, end: marks[i].end, text: b.text })) };
}
/** Silence after a piece, in seconds; pause 0 means "as natural", a number as `end` is a pause written in the text. */
export const silence = (end, pause) => (typeof end === 'number' ? end : end === 'c' ? 0.15 : end === 'p' ? (pause ? pause + 0.4 : 0.8) : pause || 0.45);

/** Subtitles of at most two lines of 42 letters; long sentences are shared out over their time. */
export function cues(marks) {
  const lines = (t, max) => { const out = ['']; for (const word of t.split(/\s+/)) { if (out.at(-1) && out.at(-1).length + word.length + 1 > max) out.push(word); else out[out.length - 1] += `${out.at(-1) ? ' ' : ''}${word}`; } return out; };
  return marks.flatMap(({ start, end, text }) => {
    const rows = lines(text, 42), groups = []; for (let i = 0; i < rows.length; i += 2) groups.push(rows.slice(i, i + 2));
    const all = groups.reduce((s, g) => s + g.join(' ').length, 0); let at = start;
    return groups.map((g) => { const to = at + ((end - start) * g.join(' ').length) / all, c = { start: at, end: to, text: g.join('\n') }; at = to; return c; });
  });
}
