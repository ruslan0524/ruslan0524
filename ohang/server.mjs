// Ohang: the web server. Listens on this computer only (127.0.0.1).
//   node server.mjs [--port 4747] [--open]
import { spawn } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { createReadStream, existsSync, mkdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { extname, join } from 'node:path';
import { Worker } from 'node:worker_threads';
import { ready } from './setup.mjs';
import { LANGS, VOICES, pieces, sayable, toSrt } from './text.mjs';

const ROOT = import.meta.dirname, DATA = process.env.OHANG_DATA || join(ROOT, 'data'), AUDIO = join(DATA, 'audio'), LIST = join(DATA, 'history.json');
const MAX_TEXT = 50_000, MAX_AUDIO = 60 * 60 * 16000 * 4; // characters; one hour of 16 kHz float samples
mkdirSync(AUDIO, { recursive: true });

// ---------- history
let items = [];
if (existsSync(LIST)) {
  try { items = JSON.parse(readFileSync(LIST, 'utf8')); }
  catch { renameSync(LIST, `${LIST}.${Date.now()}.broken`); console.error('Tarix fayli buzilgan edi, nusxasi saqlab qoʻyildi.'); }
}
const save = () => { writeFileSync(`${LIST}.tmp`, JSON.stringify(items)); renameSync(`${LIST}.tmp`, LIST); };
const newId = () => randomBytes(8).toString('hex');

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
const run = (msg, onProgress) => new Promise((ok, no) => { jobs.set(msg.id, { ok, no, onProgress }); engine().postMessage(msg); });

// ---------- requests
class Bad extends Error { constructor(m, status = 400) { super(m); this.status = status; } }
async function body(req, max) {
  const out = []; let n = 0;
  for await (const c of req) { n += c.length; if (n > max) throw new Bad('Juda katta.', 413); out.push(c); }
  return Buffer.concat(out);
}
async function json(req) { try { const v = JSON.parse((await body(req, 1_000_000)).toString('utf8')); if (v && typeof v === 'object') return v; } catch (e) { if (e instanceof Bad) throw e; } throw new Bad('Soʻrov JSON boʻlishi kerak.'); }

function speechJob(b) {
  const voice = (id) => VOICES.find((v) => v.id === id) ?? (() => { throw new Bad(`Nomaʼlum ovoz: ${String(id).slice(0, 20)}`); })();
  if (!LANGS.includes(b.lang)) throw new Bad(`Bu til qoʻllanmaydi: ${String(b.lang).slice(0, 10)}`);
  const speed = Number(b.speed ?? 1), steps = Number(b.steps ?? 8), format = b.format ?? 'mp3';
  if (!(speed >= 0.6 && speed <= 1.6)) throw new Bad('Tezlik 0.6 va 1.6 orasida boʻlsin.');
  if (!(Number.isInteger(steps) && steps >= 2 && steps <= 20)) throw new Bad('Sifat 2 va 20 orasida boʻlsin.');
  if (!['mp3', 'wav'].includes(format)) throw new Bad('Format mp3 yoki wav boʻlsin.');
  const turns = Array.isArray(b.turns) ? b.turns : [{ text: b.text, voice: b.voice }];
  if (turns.some((t) => typeof t?.text !== 'string')) throw new Bad('Matn yoʻq.');
  const chars = turns.reduce((s, t) => s + t.text.length, 0);
  if (chars > MAX_TEXT) throw new Bad(`Matn juda uzun: ${chars} belgi, chegara ${MAX_TEXT}.`, 413);
  const parts = turns.flatMap((t) => { const v = voice(t.voice), p = pieces(sayable(t.text, b.lang)).map((x) => ({ ...x, sid: v.sid })); if (p.length) p.at(-1).pause = 0.45; return p; });
  if (!parts.length) throw new Bad('Oʻqiladigan matn yoʻq.');
  parts.at(-1).pause = 0;
  return { msg: { id: newId(), op: 'speak', parts, lang: b.lang, speed, steps, format }, chars, voices: [...new Set(turns.map((t) => t.voice))], text: turns.length > 1 ? turns.map((t) => `${t.speaker ? `${t.speaker}: ` : ''}${t.text}`).join('\n') : turns[0].text };
}

/** Progress lines, then the result, as newline-separated JSON. Closing the page stops the job. */
async function streamed(res, msg, finish) {
  res.writeHead(200, { 'content-type': 'application/x-ndjson; charset=utf-8', 'cache-control': 'no-store' });
  let over = false;
  res.on('close', () => { if (!over) worker?.postMessage({ cancel: msg.id }); });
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
const slug = (t) => t.replace(/[^\p{L}\p{N}]+/gu, ' ').trim().slice(0, 40).trim() || 'ohang';

async function route(req, res, url) {
  const send = (v, status = 200) => { res.writeHead(status, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' }); res.end(JSON.stringify(v)); };
  const key = `${req.method} ${url.pathname}`;
  if (key === 'GET /api/state') return send({ voices: VOICES.map(({ sid, ...v }) => v), langs: LANGS, ready: { tts: ready('tts'), asr: ready('asr') && ready('vad') }, maxText: MAX_TEXT });
  if (key === 'GET /api/history') return send(items);
  if (key === 'POST /api/speech') {
    const j = speechJob(await json(req));
    return streamed(res, j.msg, (d) => {
      const it = { id: j.msg.id, kind: 'audio', text: j.text, voices: j.voices, lang: j.msg.lang, format: j.msg.format, seconds: d.seconds, bytes: d.audio.length, at: Date.now() };
      writeFileSync(join(AUDIO, `${it.id}.${it.format}`), d.audio); items.unshift(it); save(); return it;
    });
  }
  if (key === 'POST /api/tts') { // for scripts: the audio itself, nothing kept
    const j = speechJob(await json(req));
    try { const d = await run(j.msg); res.writeHead(200, { 'content-type': TYPES[`.${j.msg.format}`], 'content-length': d.audio.length }); return res.end(d.audio); }
    catch (e) { throw new Bad(e.message, e.code === 'NO_MODEL' ? 503 : 500); }
  }
  if (key === 'POST /api/transcribe') {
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
  const m = /^\/(api\/history|audio|srt)\/([0-9a-f]{16})$/.exec(url.pathname), it = m && items.find((i) => i.id === m[2]);
  if (m && !it) throw new Bad('Topilmadi.', 404);
  if (m?.[1] === 'audio' && req.method === 'GET' && it.kind === 'audio') return file(req, res, join(AUDIO, `${it.id}.${it.format}`), url.searchParams.has('download') && `${slug(it.text)}.${it.format}`);
  if (m?.[1] === 'srt' && req.method === 'GET' && it.kind === 'text') { res.writeHead(200, { 'content-type': 'application/x-subrip; charset=utf-8', 'content-disposition': `attachment; filename*=UTF-8''${encodeURIComponent(`${slug(it.name)}.srt`)}` }); return res.end(toSrt(it.segments)); }
  if (m?.[1] === 'api/history' && req.method === 'DELETE') { items = items.filter((i) => i !== it); save(); if (it.kind === 'audio') rmSync(join(AUDIO, `${it.id}.${it.format}`), { force: true }); return send({ ok: true }); }
  if (key === 'GET /text.mjs') { res.writeHead(200, { 'content-type': TYPES['.js'] }); return res.end(readFileSync(join(ROOT, 'text.mjs'))); }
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
    res.writeHead(e.status ?? 500, { 'content-type': 'application/json; charset=utf-8', connection: 'close' }); res.end(JSON.stringify({ error: e.status ? e.message : 'Serverda xato.' }));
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
