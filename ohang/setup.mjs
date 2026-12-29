// Downloads the open speech models into ./models (about 770 MB of downloads, 500 MB kept). Safe to run again: finished models are skipped.
//   node setup.mjs            everything
//   node setup.mjs tts        only text to speech (129 MB)
import { createHash } from 'node:crypto';
import { createWriteStream, existsSync, mkdirSync, renameSync, rmSync } from 'node:fs';
import { basename, join } from 'node:path';
import { Readable, Transform } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import bz2 from 'unbzip2-stream';
import tar from 'tar-stream';

const BASE = 'https://github.com/k2-fsa/sherpa-onnx/releases/download/';
const DIR = join(import.meta.dirname, 'models');
export const MODELS = {
  tts: { label: 'Supertonic 3 (matndan ovoz)', url: 'tts-models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2', sha: '82fa96f91c4ef8abaae3a14a3f4153facf88bed821d1f7331cec2700f432c427', keep: /\.(onnx|bin|json)$|LICENSE$/ },
  asr: { label: 'Whisper small (audiodan matn)', url: 'asr-models/sherpa-onnx-whisper-small.tar.bz2', sha: '486a46afbb7ba798507190ffe02fea2dd726049af212e774537efac6afb210a6', keep: /(int8\.onnx|tokens\.txt)$/ },
  vad: { label: 'Silero VAD (nutqni ajratish)', url: 'asr-models/silero_vad.onnx', sha: '9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6', single: true },
};
export const ready = (name) => existsSync(join(DIR, name));

async function get(name) {
  const m = MODELS[name], tmp = join(DIR, `${name}.part`), done = join(DIR, name);
  if (ready(name)) return console.log(`✓ ${m.label}: bor`);
  rmSync(tmp, { recursive: true, force: true }); mkdirSync(tmp, { recursive: true });
  const res = await fetch(BASE + m.url);
  if (!res.ok) throw new Error(`${m.label}: server javobi ${res.status}`);
  const total = Number(res.headers.get('content-length')) || 0, hash = createHash('sha256');
  let got = 0, shown = -1;
  const meter = new Transform({ transform(c, _, cb) {
    hash.update(c); got += c.length;
    const p = total ? Math.floor((got / total) * 20) * 5 : 0;
    if (p !== shown) { shown = p; process.stdout.write(`\r  ${m.label}: ${p}%   `); }
    cb(null, c);
  } });
  const src = Readable.fromWeb(res.body);
  if (m.single) await pipeline(src, meter, createWriteStream(join(tmp, basename(m.url))));
  else {
    const x = tar.extract();
    x.on('entry', (h, body, next) => {
      const file = basename(h.name); // only the bare name: an archive cannot write outside the folder
      if (h.type !== 'file' || !m.keep.test(file)) { body.resume(); body.on('end', next); return; }
      pipeline(body, createWriteStream(join(tmp, file))).then(() => next(), next);
    });
    await pipeline(src, meter, bz2(), x);
  }
  if (hash.digest('hex') !== m.sha) { rmSync(tmp, { recursive: true, force: true }); throw new Error(`${m.label}: fayl buzilgan, qayta urinib koʻring`); }
  renameSync(tmp, done);
  console.log(`\r✓ ${m.label}: tayyor      `);
}

if (process.argv[1] === import.meta.filename) {
  const want = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(MODELS);
  mkdirSync(DIR, { recursive: true });
  for (const n of want) {
    if (!MODELS[n]) { console.error(`nomaʼlum model: ${n} (${Object.keys(MODELS)})`); process.exit(2); }
    try { await get(n); } catch (e) { console.error(`\n✗ ${e.message}`); process.exitCode = 1; }
  }
}
