// Worker thread that owns the models, so the web server never blocks. One job at a time.
import { existsSync } from 'node:fs';
import { createRequire } from 'node:module';
import { cpus } from 'node:os';
import { join } from 'node:path';
import { parentPort } from 'node:worker_threads';
import { encode, pack, tidy } from './audio.mjs';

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
