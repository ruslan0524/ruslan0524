// WAV in and out, and the check of a voice sample. Plain JavaScript: also runs in the page.
export const toInt16 = (x) => Int16Array.from(x, (v) => Math.round(Math.max(-1, Math.min(1, v)) * 32767));
export function wavHeader(bytes, rate) {
  const v = new DataView(new ArrayBuffer(44)), tag = (at, s) => [...s].forEach((c, i) => v.setUint8(at + i, c.charCodeAt(0)));
  tag(0, 'RIFF'); v.setUint32(4, 36 + bytes, true); tag(8, 'WAVEfmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, rate, true); v.setUint32(28, rate * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); tag(36, 'data'); v.setUint32(40, bytes, true);
  return new Uint8Array(v.buffer);
}
export function wav(samples, rate) {
  const pcm = toInt16(samples), out = new Uint8Array(44 + pcm.length * 2), v = new DataView(out.buffer);
  out.set(wavHeader(pcm.length * 2, rate)); pcm.forEach((s, i) => v.setInt16(44 + i * 2, s, true));
  return out;
}

/** 16-bit mono sound from a WAV file or from headerless "audio/pcm;rate=24000". */
export function readPcm(b, mime = '') {
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength), tag = (at) => String.fromCharCode(...b.subarray(at, at + 4));
  let rate = Number(/rate=(\d+)/i.exec(mime)?.[1] ?? 24000), from = 0, to = b.length;
  if (b.length > 44 && tag(0) === 'RIFF') {
    for (let at = 12; at + 8 <= b.length;) {
      const id = tag(at), size = v.getUint32(at + 4, true), start = at + 8;
      if (id === 'fmt ') { if (start + 16 > b.length) return null; rate = v.getUint32(start + 4, true); if (v.getUint16(start + 2, true) !== 1 || v.getUint16(start + 14, true) !== 16) return null; }
      if (id === 'data') { from = start; to = size && start + size <= b.length ? start + size : b.length; break; }
      at = start + size + (size % 2);
    }
    if (!from) return null;
  }
  const samples = new Float32Array(Math.floor((to - from) / 2));
  for (let i = 0; i < samples.length; i++) samples[i] = v.getInt16(from + i * 2, true) / 32768;
  return samples.length > rate * 0.15 ? { rate, samples } : null;
}

export const SAMPLE = { min: 8, max: 30 }; // seconds of a voice sample
/** Is this WAV good enough to copy a voice from? Returns its length, or throws what to do better. */
export function checkSample(bytes) {
  const s = readPcm(bytes); if (!s) throw new Error('Ovoz namunasini ochib boʻlmadi.');
  const seconds = s.samples.length / s.rate; let sum = 0, loud = 0, top = 0; const w = Math.floor(s.rate / 20);
  for (let i = 0; i + w <= s.samples.length; i += w) { let e = 0; for (let j = i; j < i + w; j++) { e += s.samples[j] ** 2; if (Math.abs(s.samples[j]) > 0.985) top++; } sum++; if (Math.sqrt(e / w) > 0.012) loud++; }
  if (seconds < SAMPLE.min) throw new Error(`Namuna juda qisqa: kamida ${SAMPLE.min} soniya gapiring.`);
  if (seconds > SAMPLE.max + 1) throw new Error(`Namuna ${SAMPLE.max} soniyadan oshmasin.`);
  if (loud / sum < 0.3) throw new Error('Ovoz juda past yoki jimjitlik koʻp. Mikrofonga yaqinroq gapiring.');
  if (top / s.samples.length > 0.01) throw new Error('Ovoz juda baland, xirillab chiqqan. Mikrofondan biroz uzoqlashing.');
  return seconds;
}
