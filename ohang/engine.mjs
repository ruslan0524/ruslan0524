// Worker thread that owns the models, so the web server never blocks. One job at a time.
import { existsSync } from 'node:fs';
import { createRequire } from 'node:module';
import { cpus } from 'node:os';
import { join } from 'node:path';
import { parentPort } from 'node:worker_threads';
import { Mp3Encoder } from '@breezystack/lamejs';

const sherpa = createRequire(import.meta.url)('sherpa-onnx-node');
const M = (...p) => join(import.meta.dirname, 'models', ...p);
const threads = Math.max(1, Math.min(4, Math.floor(cpus().length / 2) || 1));
const need = (name) => { if (!existsSync(M(name))) throw Object.assign(new Error('Model hali yuklanmagan. Terminalda «npm run setup» ni ishga tushiring.'), { code: 'NO_MODEL' }); };

let tts;
function voice() {
  need('tts');
  return tts ??= new sherpa.OfflineTts({ model: { supertonic: {
    durationPredictor: M('tts', 'duration_predictor.int8.onnx'), textEncoder: M('tts', 'text_encoder.int8.onnx'),
    vectorEstimator: M('tts', 'vector_estimator.int8.onnx'), vocoder: M('tts', 'vocoder.int8.onnx'),
    ttsJson: M('tts', 'tts.json'), unicodeIndexer: M('tts', 'unicode_indexer.bin'), voiceStyle: M('tts', 'voice.bin'),
  }, numThreads: threads, provider: 'cpu' } });
}

const cancelled = new Set();
const stopIf = (id) => { if (cancelled.delete(id)) throw Object.assign(new Error('Bekor qilindi'), { code: 'CANCELLED' }); };
const breathe = () => new Promise((r) => setImmediate(r)); // lets a cancel message in

/** Silence at both ends is cut, loudness is evened out so that all voices sound equally loud. */
function tidy(x, rate) {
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
const toInt16 = (x) => Int16Array.from(x, (v) => Math.round(Math.max(-1, Math.min(1, v)) * 32767));
function mp3(pcm, rate) {
  const enc = new Mp3Encoder(1, rate, rate >= 32000 ? 128 : 96), out = [];
  for (let i = 0; i < pcm.length; i += 1152) { const c = enc.encodeBuffer(pcm.subarray(i, i + 1152)); if (c.length) out.push(Buffer.from(c)); }
  out.push(Buffer.from(enc.flush()));
  return Buffer.concat(out);
}
function wav(pcm, rate) {
  const h = Buffer.alloc(44), n = pcm.length * 2;
  h.write('RIFF', 0); h.writeUInt32LE(36 + n, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(1, 22);
  h.writeUInt32LE(rate, 24); h.writeUInt32LE(rate * 2, 28); h.writeUInt16LE(2, 32); h.writeUInt16LE(16, 34); h.write('data', 36); h.writeUInt32LE(n, 40);
  return Buffer.concat([h, Buffer.from(pcm.buffer, pcm.byteOffset, n)]);
}

/** parts: [{ text, sid, pause }] */
async function speak({ id, parts, lang, speed, steps, format }) {
  const t = voice(), rate = t.sampleRate, chunks = [];
  for (const [i, p] of parts.entries()) {
    stopIf(id);
    const y = tidy(t.generate({ text: p.text, enableExternalBuffer: false, generationConfig: { sid: p.sid, speed: speed * p.tempo, numSteps: steps, extra: { lang } } }).samples, rate);
    if (y) chunks.push(y, new Float32Array(Math.round(rate * p.pause)));
    parentPort.postMessage({ id, progress: (i + 1) / parts.length });
    await breathe();
  }
  return pack(chunks, rate, format);
}
/** Recordings made elsewhere: [{ rate, samples, pause }] */
function encode({ clips, format }) {
  const rate = clips[0].rate;
  if (clips.some((c) => c.rate !== rate)) throw new Error('Ovoz boʻlaklari bir xil emas.');
  return pack(clips.flatMap((c) => { const y = tidy(c.samples, rate); return y ? [y, new Float32Array(Math.round(rate * c.pause))] : []; }), rate, format);
}
function pack(chunks, rate, format) {
  const all = new Float32Array(chunks.reduce((s, c) => s + c.length, 0));
  let at = 0; for (const c of chunks) { all.set(c, at); at += c.length; }
  if (!all.length) throw new Error('Ovoz chiqmadi. Matnni oʻzgartirib koʻring.');
  const pcm = toInt16(all);
  return { audio: format === 'wav' ? wav(pcm, rate) : mp3(pcm, rate), seconds: all.length / rate };
}

let asr, asrLang;
function listener(lang) {
  need('asr'); need('vad');
  if (!asr || asrLang !== lang) {
    asr = new sherpa.OfflineRecognizer({ featConfig: { sampleRate: 16000, featureDim: 80 }, modelConfig: {
      whisper: { encoder: M('asr', 'small-encoder.int8.onnx'), decoder: M('asr', 'small-decoder.int8.onnx'), language: lang, task: 'transcribe', tailPaddings: -1 },
      tokens: M('asr', 'small-tokens.txt'), numThreads: threads, provider: 'cpu' } });
    asrLang = lang;
  }
  return asr;
}

/** pcm: 16 kHz mono Float32Array → [{ start, end, text }] */
async function listen({ id, pcm, lang }) {
  const rec = listener(lang), W = 512, segs = [];
  const vad = new sherpa.Vad({ sileroVad: { model: M('vad', 'silero_vad.onnx'), threshold: 0.45, minSpeechDuration: 0.2, minSilenceDuration: 0.35, maxSpeechDuration: 12, windowSize: W }, sampleRate: 16000, numThreads: 1 }, 60);
  // Neighbouring bits of speech are read together (up to 8 s): faster, and the model hears whole sentences.
  let from = -1, to = -1;
  const flush = async () => {
    if (from < 0) return;
    stopIf(id);
    const a = Math.max(0, from - 1600), b = Math.min(pcm.length, to + 1600), st = rec.createStream();
    st.setOption('max_tokens_per_second', '25'); // the default of 6 cuts sentences off
    st.acceptWaveform({ samples: pcm.slice(a, b), sampleRate: 16000 });
    rec.decode(st);
    const text = rec.getResult(st).text.trim();
    if (/[\p{L}\p{N}]/u.test(text)) segs.push({ start: from / 16000, end: to / 16000, text });
    parentPort.postMessage({ id, progress: Math.min(0.99, to / pcm.length) });
    from = -1;
    await breathe();
  };
  const drain = async () => {
    while (!vad.isEmpty()) {
      const s = vad.front(false), end = s.start + s.samples.length; vad.pop();
      if (from >= 0 && (end - from > 8 * 16000 || s.start - to > 0.9 * 16000)) await flush();
      if (from < 0) from = s.start;
      to = end;
    }
  };
  for (let i = 0; i < pcm.length; i += W) {
    const w = new Float32Array(W); w.set(pcm.subarray(i, i + W));
    vad.acceptWaveform(w); await drain();
  }
  vad.flush(); await drain(); await flush();
  return { segments: segs, seconds: pcm.length / 16000 };
}

let queue = Promise.resolve();
parentPort.on('message', (m) => {
  if (m.cancel) return cancelled.add(m.cancel);
  queue = queue.then(async () => {
    try { stopIf(m.id); parentPort.postMessage({ id: m.id, done: await ({ speak, listen, encode }[m.op](m)) }); }
    catch (e) { parentPort.postMessage({ id: m.id, error: e.message, code: e.code }); }
    cancelled.delete(m.id);
  });
});
