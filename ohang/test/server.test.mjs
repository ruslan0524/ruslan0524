// Runs the real server with real models in a temporary data folder. Needs: npm run setup
import test, { after, before } from 'node:test'; import assert from 'node:assert/strict';
import { spawn } from 'node:child_process'; import { mkdtempSync, readdirSync, rmSync } from 'node:fs'; import { request } from 'node:http'; import { tmpdir } from 'node:os'; import { join } from 'node:path';
let p, base; const data = mkdtempSync(join(tmpdir(), 'ohang-'));
before(async () => {
  p = spawn(process.execPath, [join(import.meta.dirname, '../server.mjs'), '--port', '0'], { env: { ...process.env, OHANG_DATA: data } });
  base = await new Promise((ok, no) => { p.stdout.on('data', (d) => { const m = /http:\S+/.exec(d); if (m) ok(m[0]); }); p.on('exit', no); });
});
after(() => { p.kill(); rmSync(data, { recursive: true, force: true }); });
const post = (path, b, headers) => fetch(base + path, { method: 'POST', body: typeof b === 'string' ? b : JSON.stringify(b), headers });
const last = async (r) => JSON.parse((await r.text()).trim().split('\n').at(-1));
const raw = (headers, path = '/api/state') => new Promise((ok) => { const u = new URL(base); request({ host: u.hostname, port: u.port, path, headers }, (r) => { r.resume(); ok(r.statusCode); }).end(); });

test('dialogue → file → range → transcript → delete', async () => {
  const { item } = await last(await post('/api/speech', { lang: 'de', turns: [{ speaker: 'Anna', voice: 'F1', text: 'Guten Morgen, wo ist der Bahnhof?' }, { speaker: 'Max', voice: 'M2', text: 'Gehen Sie bitte geradeaus.' }] }));
  assert.ok(item.seconds > 2 && item.seconds < 9); assert.deepEqual(item.voices, ['F1', 'M2']);
  const part = await fetch(`${base}/audio/${item.id}`, { headers: { range: 'bytes=0-99' } });
  assert.equal(part.status, 206); assert.equal((await part.arrayBuffer()).byteLength, 100);
  assert.equal(readdirSync(join(data, 'audio')).length, 1);
  assert.equal((await fetch(`${base}/api/history/${item.id}`, { method: 'DELETE' })).status, 200);
  assert.equal(readdirSync(join(data, 'audio')).length, 0); assert.equal((await fetch(`${base}/audio/${item.id}`)).status, 404);
});
test('script endpoint returns WAV that the transcriber understands', async () => {
  const r = await post('/api/tts', { lang: 'de', voice: 'M1', format: 'wav', text: 'Heute ist das Wetter sehr schön.' });
  assert.equal(r.headers.get('content-type'), 'audio/wav');
  const b = Buffer.from(await r.arrayBuffer()), rate = b.readUInt32LE(24); assert.equal(b.toString('latin1', 0, 4), 'RIFF');
  const n = (b.length - 44) / 2, out = new Float32Array(Math.floor((n * 16000) / rate));
  for (let i = 0; i < out.length; i++) { const x = (i * rate) / 16000, k = Math.floor(x), v = (j) => b.readInt16LE(44 + 2 * Math.min(n - 1, j)) / 32768; out[i] = v(k) + (v(k + 1) - v(k)) * (x - k); }
  const { item } = await last(await fetch(`${base}/api/transcribe?lang=de&name=t`, { method: 'POST', body: out }));
  assert.match(item.text, /Wetter sehr schön/i);
  assert.match(await (await fetch(`${base}/srt/${item.id}`)).text(), /^1\n00:00:/);
});
test('bad input is refused', async () => {
  for (const b of ['x', '[]', { lang: 'de', voice: 'F1', text: ' ... ' }, { lang: 'uz', voice: 'F1', text: 'Salom' }, { lang: 'de', voice: 'Q', text: 'a' }, { lang: 'de', voice: 'F1', text: 'a', speed: 9 }, { lang: 'de', voice: 'F1' }, { lang: 'de', voice: 'F1', text: 'a', format: '../x' }]) assert.equal((await post('/api/speech', b)).status, 400, JSON.stringify(b));
  assert.equal((await post('/api/speech', { lang: 'de', voice: 'F1', text: 'a'.repeat(50001) })).status, 413);
  assert.equal(await raw({}, '/../server.mjs'), 404); assert.equal(await raw({}, '/%2e%2e/package.json'), 404);
});
test('other web pages cannot use it', async () => {
  assert.equal(await raw({ host: 'evil.example' }), 403); assert.equal(await raw({ origin: 'https://evil.example' }), 403); assert.equal(await raw({}), 200);
});
test('closing the request cancels a long job', async () => {
  const c = new AbortController(), r = await fetch(`${base}/api/speech`, { method: 'POST', signal: c.signal, body: JSON.stringify({ lang: 'de', voice: 'F1', text: 'Das ist ein ziemlich langer Satz über das Wetter. '.repeat(200) }) });
  await r.body.getReader().read(); c.abort();
  const t = Date.now(); assert.equal((await post('/api/tts', { lang: 'de', voice: 'F1', text: 'Hallo.' })).status, 200);
  assert.ok(Date.now() - t < 12000); assert.ok((await (await fetch(`${base}/api/history`)).json()).every((i) => i.kind === 'text'));
});
