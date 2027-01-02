// Ohang: the web server. Listens on this computer only (127.0.0.1).
//   node server.mjs [--port 4747] [--open]
import { spawn } from 'node:child_process';
import { createReadStream, existsSync, mkdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { extname, join } from 'node:path';
import { Worker } from 'node:worker_threads';
import { CLOUD_VOICES, checkKey, providerOf, speakCloud } from './cloud.mjs';
import { ENGINES, engineOf, enroll, forget } from './clone.mjs';
import { Bad, MAX_CHUNK_BYTES, MAX_CHUNKS, MAX_TEXT, cloneJob, editClone, engineKey, engineKeys, newId, projectJob, publicClone, speechJob } from './job.mjs';
import { ready } from './setup.mjs';
import { LANGS, VOICES, toSrt } from './text.mjs';
import { wav } from './wave.mjs';

const ROOT = import.meta.dirname, DATA = process.env.OHANG_DATA || join(ROOT, 'data'), AUDIO = join(DATA, 'audio'), LIST = join(DATA, 'history.json');
const MAX_AUDIO = 60 * 60 * 16000 * 4; // one hour of 16 kHz float samples
mkdirSync(AUDIO, { recursive: true });

// ---------- history
let items = [];
if (existsSync(LIST)) {
  try { items = JSON.parse(readFileSync(LIST, 'utf8')); }
  catch { renameSync(LIST, `${LIST}.${Date.now()}.broken`); console.error('Tarix fayli buzilgan edi, nusxasi saqlab qoʻyildi.'); }
}
const save = () => { writeFileSync(`${LIST}.tmp`, JSON.stringify(items)); renameSync(`${LIST}.tmp`, LIST); };

// ---------- copies of people's voices: data/voices/<id>.wav and a list
const OWN = join(DATA, 'voices'), OWN_LIST = join(OWN, 'voices.json');
mkdirSync(OWN, { recursive: true });
let clones = existsSync(OWN_LIST) ? JSON.parse(readFileSync(OWN_LIST, 'utf8')) : [];
const saveClones = () => { writeFileSync(`${OWN_LIST}.tmp`, JSON.stringify(clones)); renameSync(`${OWN_LIST}.tmp`, OWN_LIST); };
const samplesOf = (ids) => Object.fromEntries(ids.map((id) => { const c = clones.find((x) => x.id === id), engine = engineOf(c); return [id, { engine, key: engineKey(engine, key, keys), text: c.text, remote: c.remote, ...(!c.remote && { audio: readFileSync(join(OWN, `${id}.wav`)).toString('base64') }) }]; }));

// ---------- the user's key: only in this file on this computer, never sent to the page or written to the log
const KEY = join(DATA, 'key.txt');
let key = existsSync(KEY) ? readFileSync(KEY, 'utf8').trim() : '';
const keyFile = (e) => join(DATA, `key-${e}.txt`), keys = {}; // services for copied voices, each with its own key
for (const e of ['elevenlabs', 'fish']) if (existsSync(keyFile(e))) keys[e] = readFileSync(keyFile(e), 'utf8').trim();
const keyKind = () => (key ? providerOf(key) : null);

// ---------- engine
let worker; const jobs = new Map();
function engine() {
  if (worker) return worker;
  worker = new Worker(join(ROOT, 'engine.mjs'));
  worker.on('message', (m) => {
    const j = jobs.get(m.id); if (!j) return;
    if (m.progress !== undefined) return j.onProgress?.(m.progress);
    jobs.delete(m.id);
    if (m.error) j.no(Object.assign(new Error(m.error), { code: m.code })); else j.ok(m.done);
  });
  const down = (e) => { worker = null; for (const j of jobs.values()) j.no(new Error(`Ovoz dvigateli toʻxtab qoldi: ${e?.message ?? e}`)); jobs.clear(); };
  worker.on('error', down); worker.on('exit', (c) => { if (worker) down(`kod ${c}`); });
  return worker;
}
async function run(msg, onProgress) {
  if (!msg.cloud) return post(msg, onProgress);
  const c = new AbortController(); online.set(msg.id, c);
  try {
    const clips = await speakCloud({ key, lang: msg.lang, parts: msg.parts, style: msg.cloud, copyStyle: msg.copyStyle, samples: samplesOf(msg.own), speed: msg.speed, signal: c.signal, onProgress });
    if (msg.raw && clips.length === 1) return { audio: wav(clips[0].samples, clips[0].rate), seconds: clips[0].samples.length / clips[0].rate }; // the page trims and levels it itself
    return await post({ id: msg.id, op: 'encode', format: msg.format, clips });
  }
  finally { online.delete(msg.id); }
}
const online = new Map();
const post = (msg, onProgress) => new Promise((ok, no) => { jobs.set(msg.id, { ok, no, onProgress }); engine().postMessage(msg); });

// ---------- requests
async function body(req, max) {
  const out = []; let n = 0;
  for await (const c of req) { n += c.length; if (n > max) throw new Bad('Juda katta.', 413); out.push(c); }
  return Buffer.concat(out);
}
async function json(req, max = 1_000_000) { try { const v = JSON.parse((await body(req, max)).toString('utf8')); if (v && typeof v === 'object') return v; } catch (e) { if (e instanceof Bad) throw e; } throw new Bad('Soʻrov JSON boʻlishi kerak.'); }

const job = (b) => { const j = speechJob(b, { key, keys, clones }); j.msg.own = j.own; return j; };

/** Progress lines, then the result, as newline-separated JSON. Closing the page stops the job. */
async function streamed(res, msg, finish) {
  res.writeHead(200, { 'content-type': 'application/x-ndjson; charset=utf-8', 'cache-control': 'no-store' }); res.flushHeaders();
  let over = false;
  res.on('close', () => { if (!over && online.has(msg.id)) online.get(msg.id).abort(); else if (!over) worker?.postMessage({ cancel: msg.id }); });
  try { const done = await run(msg, (p) => res.write(`${JSON.stringify({ progress: p })}\n`)); over = true; res.end(`${JSON.stringify({ item: finish(done) })}\n`); }
  catch (e) { over = true; res.end(`${JSON.stringify({ error: e.message, code: e.code })}\n`); }
}

const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.mp3': 'audio/mpeg', '.wav': 'audio/wav' };
function file(req, res, path, name) {
  const size = statSync(path).size, h = { 'content-type': TYPES[extname(path)] ?? 'application/octet-stream', 'accept-ranges': 'bytes', 'cache-control': 'no-cache' };
  if (name) h['content-disposition'] = `attachment; filename*=UTF-8''${encodeURIComponent(name)}`;
  const r = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range ?? '');
  if (r && (r[1] || r[2])) {
    const start = r[1] ? +r[1] : Math.max(0, size - +r[2]), end = r[1] && r[2] ? Math.min(+r[2], size - 1) : size - 1;
    if (start > end) { res.writeHead(416, { 'content-range': `bytes */${size}` }); return res.end(); }
    res.writeHead(206, { ...h, 'content-range': `bytes ${start}-${end}/${size}`, 'content-length': end - start + 1 });
    return createReadStream(path, { start, end }).pipe(res);
  }
  res.writeHead(200, { ...h, 'content-length': size }); createReadStream(path).pipe(res);
}
const SHARED = ['/text.mjs', '/wave.mjs', '/uzbek.mjs', '/mix.mjs', '/audio.mjs']; // also used by the page
const slug = (t) => t.replace(/[^\p{L}\p{N}]+/gu, ' ').trim().slice(0, 40).trim() || 'ohang';

const enrolled = async (v, bytes) => { try { return await enroll(v, bytes, engineKey(v.engine, key, keys)); } catch (e) { throw new Bad(e.message); } };
async function route(req, res, url) {
  const send = (v, status = 200) => { res.writeHead(status, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' }); res.end(JSON.stringify(v)); };
  const at = `${req.method} ${url.pathname}`;
  if (at === 'GET /api/state') return send({ voices: [...VOICES.map(({ sid, tempo, ...v }) => ({ ...v, cloud: false })), ...clones.map(publicClone), ...CLOUD_VOICES.map((v) => ({ ...v, cloud: true }))], key: keyKind(), engines: engineKeys(key, keys), langs: LANGS, ready: { tts: ready('tts'), asr: ready('asr') && ready('vad') }, maxText: MAX_TEXT });
  if (at === 'GET /api/history') return send(items);
  if (at === 'PUT /api/key') {
    const v = (await json(req)).key; if (typeof v !== 'string') throw new Bad('Kalit yoʻq.');
    try { await checkKey(v.trim()); } catch (e) { throw new Bad(e.message, 400); }
    writeFileSync(KEY, v.trim(), { mode: 0o600 }); key = v.trim(); return send({ key: keyKind() });
  }
  if (at === 'DELETE /api/key') { rmSync(KEY, { force: true }); key = ''; return send({ key: null }); }
  const ek = /^\/api\/key\/(elevenlabs|fish)$/.exec(url.pathname)?.[1]; // keys of the copying services
  if (ek && req.method === 'PUT') {
    const v = String((await json(req)).key ?? '').trim(); if (!/^[\w.-]{16,200}$/.test(v)) throw new Bad(`Bu ${ENGINES[ek].name} kalitiga oʻxshamaydi.`);
    let r; try { r = await ENGINES[ek].check(v); } catch (e) { throw new Bad(e.message); }
    writeFileSync(keyFile(ek), v, { mode: 0o600 }); keys[ek] = v; return send({ engines: engineKeys(key, keys), note: r.note });
  }
  if (ek && req.method === 'DELETE') { rmSync(keyFile(ek), { force: true }); delete keys[ek]; return send({ engines: engineKeys(key, keys) }); }
  if (at === 'POST /api/voices') {
    const { voice, bytes } = cloneJob(await json(req, 16_000_000)); // two minutes of 44.1 kHz
    Object.assign(voice, await enrolled(voice, bytes));
    writeFileSync(join(OWN, `${voice.id}.wav`), bytes, { mode: 0o600 }); clones.unshift(voice); saveClones(); return send(publicClone(voice));
  }
  const o = /^\/(api\/voices|sample)\/(own-[0-9a-f]{16})$/.exec(url.pathname), own = o && clones.find((c) => c.id === o[2]);
  if (o && !own) throw new Bad('Topilmadi.', 404);
  if (o?.[1] === 'sample' && req.method === 'GET') return file(req, res, join(OWN, `${own.id}.wav`));
  if (o?.[1] === 'api/voices' && req.method === 'GET') return send({ ...publicClone(own), text: own.text });
  if (o?.[1] === 'api/voices' && req.method === 'PUT') {
    const { next, fresh } = editClone(own, await json(req));
    if (fresh) { Object.assign(next, await enrolled(next, readFileSync(join(OWN, `${own.id}.wav`)))); await forget(own, engineKey(engineOf(own), key, keys)).catch(() => {}); }
    clones = clones.map((c) => (c.id === own.id ? next : c)); saveClones(); return send(publicClone(next));
  }
  if (o && req.method === 'DELETE') {
    const left = await forget(own, engineKey(engineOf(own), key, keys)).then(() => own.remote && !engineKey(engineOf(own), key, keys), () => true); // also deleted at the service
    clones = clones.filter((c) => c.id !== own.id); saveClones(); rmSync(join(OWN, `${own.id}.wav`), { force: true }); return send({ ok: true, left: left ? ENGINES[engineOf(own)].name : undefined });
  }
  if (at === 'POST /api/speech') {
    const j = job(await json(req));
    return streamed(res, j.msg, (d) => {
      const it = { id: j.msg.id, kind: 'audio', text: j.text, voices: j.voices, lang: j.msg.lang, format: j.msg.format, seconds: d.seconds, bytes: d.audio.length, at: Date.now() };
      writeFileSync(join(AUDIO, `${it.id}.${it.format}`), d.audio); items.unshift(it); save(); return it;
    });
  }
  if (at === 'POST /api/tts') { // for scripts: the audio itself, nothing kept
    const j = job(await json(req)); let over = false;
    res.on('close', () => { if (over) return; if (online.has(j.msg.id)) online.get(j.msg.id).abort(); else worker?.postMessage({ cancel: j.msg.id }); });
    try { const d = await run(j.msg); over = true; res.writeHead(200, { 'content-type': TYPES[`.${j.msg.format}`], 'content-length': d.audio.length }); return res.end(d.audio); }
    catch (e) { over = true; throw Object.assign(new Bad(e.message, e.code === 'NO_MODEL' ? 503 : 500), { code: e.code, wait: e.wait }); }
  }
  if (at === 'POST /api/transcribe') {
    const lang = url.searchParams.get('lang') ?? '', name = (url.searchParams.get('name') ?? 'audio').slice(0, 120);
    if (lang && lang !== 'uz' && !LANGS.includes(lang)) throw new Bad('Bu til qoʻllanmaydi.');
    const b = await body(req, MAX_AUDIO);
    if (b.length < 4800 * 4 || b.length % 4) throw new Bad('Audio juda qisqa.');
    const pcm = new Float32Array(b.length / 4); Buffer.from(pcm.buffer).set(b);
    return streamed(res, { id: newId(), op: 'listen', pcm, lang }, (d) => {
      const it = { id: newId(), kind: 'text', text: d.segments.map((s) => s.text).join(' '), segments: d.segments, name, lang, seconds: d.seconds, at: Date.now() };
      items.unshift(it); save(); return it;
    });
  }
  // ---------- projects: data/audio/<id>/<chunk>.wav, the rest in the history list
  const pr = /^\/(api\/history|audio)\/([0-9a-f]{16})(?:\/(\d{1,4}))?$/.exec(url.pathname), saved = pr && items.find((i) => i.id === pr[2]);
  if (pr?.[1] === 'api/history' && !pr[3] && req.method === 'PUT') {
    if (saved && saved.v !== 2) throw new Bad('Bu eski yozuvni oʻzgartirib boʻlmaydi.');
    const it = projectJob(await json(req, 8_000_000), pr[2], saved?.at);
    if (saved) items[items.indexOf(saved)] = it; else items.unshift(it);
    save(); return send(it);
  }
  if (pr?.[1] === 'audio' && pr[3] && saved?.v === 2 && +pr[3] < MAX_CHUNKS) {
    const path = join(AUDIO, saved.id, `${+pr[3]}.wav`);
    if (req.method === 'PUT') { const b = await body(req, MAX_CHUNK_BYTES); if (b.toString('latin1', 0, 4) !== 'RIFF') throw new Bad('WAV kerak.'); mkdirSync(join(AUDIO, saved.id), { recursive: true }); writeFileSync(`${path}.tmp`, b); renameSync(`${path}.tmp`, path); return send({ ok: true }); }
    if (req.method === 'GET' && existsSync(path)) return file(req, res, path);
  }
  const m = /^\/(api\/history|audio|srt)\/([0-9a-f]{16})$/.exec(url.pathname), it = m && items.find((i) => i.id === m[2]);
  if (m && !it) throw new Bad('Topilmadi.', 404);
  if (m?.[1] === 'audio' && req.method === 'GET' && it.format) return file(req, res, join(AUDIO, `${it.id}.${it.format}`), url.searchParams.has('download') && `${slug(it.text)}.${it.format}`);
  if (m?.[1] === 'srt' && req.method === 'GET' && it.kind === 'text') { res.writeHead(200, { 'content-type': 'application/x-subrip; charset=utf-8', 'content-disposition': `attachment; filename*=UTF-8''${encodeURIComponent(`${slug(it.name)}.srt`)}` }); return res.end(toSrt(it.segments)); }
  if (m?.[1] === 'api/history' && req.method === 'DELETE') { items = items.filter((i) => i !== it); save(); if (it.v === 2) rmSync(join(AUDIO, it.id), { recursive: true, force: true }); else if (it.kind === 'audio') rmSync(join(AUDIO, `${it.id}.${it.format}`), { force: true }); return send({ ok: true }); }
  if (at === 'GET /lamejs.js') return file(req, res, join(ROOT, 'node_modules', '@breezystack', 'lamejs', 'dist', 'lamejs.js'));
  if (req.method === 'GET' && SHARED.includes(url.pathname)) { res.writeHead(200, { 'content-type': TYPES['.js'] }); return res.end(readFileSync(join(ROOT, url.pathname.slice(1)))); }
  if (req.method === 'GET') {
    const p = url.pathname === '/' ? '/index.html' : url.pathname;
    if (/^\/([\w-]+\/)*[\w-]+\.\w+$/.test(p) && existsSync(join(ROOT, 'public', p))) return file(req, res, join(ROOT, 'public', p));
  }
  throw new Bad('Topilmadi.', 404);
}

const arg = (n) => { const i = process.argv.indexOf(n); return i > 0 ? process.argv[i + 1] : undefined; };
const PORT = Number(arg('--port') ?? process.env.PORT ?? 4747);
const server = createServer(async (req, res) => {
  try {
    // Only pages of this app may talk to it: a foreign web page cannot use the studio through the visitor's browser.
    const host = req.headers.host ?? '', local = /^(127\.0\.0\.1|localhost)(:\d+)?$/.test(host);
    if (!local || (req.headers.origin && req.headers.origin !== `http://${host}`)) throw new Bad('Ruxsat yoʻq.', 403);
    await route(req, res, new URL(req.url, `http://${host}`));
  } catch (e) {
    if (!e.status) console.error(e);
    if (res.headersSent) return res.end();
    res.writeHead(e.status ?? 500, { 'content-type': 'application/json; charset=utf-8', connection: 'close' }); res.end(JSON.stringify({ error: e.status ? e.message : 'Serverda xato.', code: e.code, wait: e.wait }));
  }
});
server.on('error', (e) => { console.error(e.code === 'EADDRINUSE' ? `${PORT}-port band. Ohang allaqachon ochiq boʻlishi mumkin: http://127.0.0.1:${PORT}` : e.message); process.exit(1); });
server.listen(PORT, '127.0.0.1', () => {
  const link = `http://127.0.0.1:${server.address().port}`;
  console.log(`Ohang tayyor: ${link}   (toʻxtatish: Ctrl+C)`);
  if (process.argv.includes('--open')) {
    const [cmd, args] = process.platform === 'win32' ? ['cmd', ['/c', 'start', '', link]] : [process.platform === 'darwin' ? 'open' : 'xdg-open', [link]];
    spawn(cmd, args, { stdio: 'ignore', detached: true }).on('error', () => {}).unref();
  }
});
