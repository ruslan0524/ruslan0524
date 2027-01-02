// Copied voices at ElevenLabs and Fish Audio, against stand-ins for both. No real key, no costs.
import test, { after, before } from 'node:test'; import assert from 'node:assert/strict';
import { spawn } from 'node:child_process'; import { mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs'; import { createServer } from 'node:http'; import { tmpdir } from 'node:os'; import { join } from 'node:path';
import { Mp3Encoder } from '@breezystack/lamejs'; import { examine, wav } from '../wave.mjs';
const EK = `sk_${'e'.repeat(48)}`, FK = 'f'.repeat(32), data = mkdtempSync(join(tmpdir(), 'ohang-')), R = 44100;
const tone = (sec, amp = 0.3) => Float32Array.from({ length: sec * R }, (_, i) => (i % (R * 2) < R * 1.6 ? amp * Math.sin(i / 30) : 0)), sample = (sec) => Buffer.from(wav(tone(sec), R)).toString('base64');
const mp3 = () => { const e = new Mp3Encoder(1, R, 96), x = Int16Array.from({ length: R }, (_, i) => 8000 * Math.sin(i / 20)); return Buffer.concat([Buffer.from(e.encodeBuffer(x)), Buffer.from(e.flush())]); };
let p, base, fake, log = '', calls = [], mode = 'ok', n = 0;
before(async () => {
  fake = createServer(async (q, r) => {
    const body = await new Response(q).arrayBuffer(), type = q.headers['content-type'] ?? '', c = { at: `${q.method} ${q.url}`, h: q.headers }; calls.push(c);
    if (type.startsWith('multipart')) c.form = await new Response(body, { headers: { 'content-type': type } }).formData(); else if (body.byteLength) c.j = JSON.parse(Buffer.from(body));
    const end = (s, v, t = 'application/json') => { r.writeHead(s, { 'content-type': t }); r.end(typeof v === 'object' && !Buffer.isBuffer(v) ? JSON.stringify(v) : v); };
    if (q.headers['xi-api-key'] !== EK && q.headers.authorization !== `Bearer ${FK}`) return end(401, { detail: { status: 'invalid_api_key' } });
    if (q.url === '/v1/user/subscription') return mode === 'narrow' ? end(401, { detail: { status: 'missing_permissions' } }) : end(200, { character_count: 1000, character_limit: 30000, can_use_instant_voice_cloning: mode !== 'free' });
    if (q.url === '/v1/voices/add') return mode === 'free' ? end(400, { detail: { status: 'can_not_use_instant_voice_cloning' } }) : end(200, { voice_id: `el${++n}`, requires_verification: false });
    if (q.url === '/wallet/self/api-credit') return end(200, { credit: '4.5' });
    if (c.at === 'POST /model') return end(201, { _id: `fa${++n}`, state: 'trained' });
    if (q.method === 'DELETE') return mode === 'down' ? end(500, {}) : end(200, {});
    if (q.url.startsWith('/v1/text-to-speech/')) return mode === 'gone' ? end(404, { detail: { status: 'voice_not_found' } }) : mode === 'empty' ? end(401, { detail: { status: 'quota_exceeded' } }) : end(200, mp3(), 'audio/mpeg');
    if (q.url === '/v1/tts') return end(200, Buffer.from(wav(tone(1), R)), 'audio/wav');
    end(404, {});
  }).listen(0, '127.0.0.1'); await new Promise((ok) => fake.on('listening', ok)); const u = `http://127.0.0.1:${fake.address().port}`;
  p = spawn(process.execPath, [join(import.meta.dirname, '../server.mjs'), '--port', '0'], { env: { ...process.env, OHANG_DATA: data, OHANG_ELEVENLABS_URL: u, OHANG_FISH_URL: u, OHANG_OPENROUTER_URL: u } });
  p.stderr.on('data', (d) => { log += d; }); base = await new Promise((ok, no) => { p.stdout.on('data', (d) => { log += d; const m = /http:\S+/.exec(d); if (m) ok(m[0]); }); p.on('exit', no); });
});
after(() => { p.kill(); fake.closeAllConnections(); fake.close(); rmSync(data, { recursive: true, force: true }); });
const call = async (method, path, b) => { const r = await fetch(base + path, { method, ...(b && { body: JSON.stringify(b) }) }); return { status: r.status, j: await r.json() }; };
const add = (o) => call('POST', '/api/voices', { name: 'Ovozim', text: 'Assalomu alaykum!', lang: 'uz', consent: true, engine: 'elevenlabs', audio: sample(20), ...o });
const tts = (o) => fetch(`${base}/api/tts`, { method: 'POST', body: JSON.stringify({ lang: 'uz', text: 'Soat 18:30 da kel.', format: 'wav', ...o }) });
let v;
test('keys of the copying services: checked, kept apart, never shown', async () => {
  assert.match((await add()).j.error, /ElevenLabs kalitini ulang/);
  assert.equal((await call('PUT', '/api/key/elevenlabs', { key: 'x' })).status, 400); assert.match((await call('PUT', '/api/key/elevenlabs', { key: `sk_${'0'.repeat(48)}` })).j.error, /notoʻgʻri/); assert.equal((await call('PUT', '/api/key/other', { key: EK })).status, 404);
  const a = await call('PUT', '/api/key/elevenlabs', { key: ` ${EK} ` }); assert.deepEqual(a.j, { engines: { openrouter: false, elevenlabs: true, fish: false }, note: 'Qolgan kredit: 29.000' });
  assert.match((await call('PUT', '/api/key/fish', { key: FK })).j.note, /4\.50/); assert.equal(statSync(join(data, 'key-fish.txt')).mode & 0o777, 0o600);
  const s = await (await fetch(`${base}/api/state`)).text(); assert.ok(!s.includes('eeeeeeee') && !s.includes('ffffffff')); assert.equal(JSON.parse(s).key, null);
  mode = 'narrow'; assert.equal((await call('PUT', '/api/key/elevenlabs', { key: EK })).status, 200); mode = 'ok';
  assert.match((await call('PUT', '/api/key', { key: EK })).j.error, /Ovozim/);
});
test('ElevenLabs: made once, then Eleven v4 in Uzbek with the same voice', async () => {
  mode = 'free'; assert.match((await add()).j.error, /Pullik tarif/); mode = 'ok';
  calls = []; const r = await add(); assert.equal(r.status, 200, r.j.error); v = r.j; assert.deepEqual([v.engine, v.stretch, v.said, v.text, v.remote], ['elevenlabs', true, true, undefined, undefined]);
  const f = calls[0].form; assert.equal(f.get('name'), 'Ovozim'); assert.equal(f.get('remove_background_noise'), 'false'); assert.equal(Buffer.from(await f.get('files').arrayBuffer()).toString('base64'), sample(20));
  calls = []; assert.equal((await tts({ voice: v.id })).status, 200); assert.equal(calls.length, 1); assert.equal(calls[0].h['xi-api-key'], EK); assert.match(calls[0].at, /^POST \/v1\/text-to-speech\/el\d\?output_format=mp3_44100_128$/);
  const { j } = calls[0]; assert.deepEqual([j.model_id, j.language_code, j.text], ['eleven_v4', 'uz', 'Soat oʻn sakkiz oʻttiz da kel.']); assert.ok(j.voice_settings.similarity_boost > 0.8);
  calls = []; await tts({ voice: v.id, mood: 'quvnoq' }); assert.match(calls[0].j.text, /^\[[^\]]+\] Soat/);
  mode = 'gone'; assert.match((await (await tts({ voice: v.id })).json()).error, /qayta ulang/); mode = 'empty'; assert.match((await (await tts({ voice: v.id })).json()).error, /mablagʻ/); mode = 'ok';
});
test('transcript can be corrected, voice can move to Fish Audio', async () => {
  calls = []; let r = await call('PUT', `/api/voices/${v.id}`, { text: 'Assalomu  alaykum, doʻstlar!' }); assert.equal(r.status, 200); assert.equal(calls.length, 0); assert.equal(r.j.rev, 1); assert.equal((await call('GET', `/api/voices/${v.id}`)).j.text, 'Assalomu alaykum, doʻstlar!');
  r = await call('PUT', `/api/voices/${v.id}`, { engine: 'fish' }); assert.equal(r.status, 200); assert.deepEqual(calls.map((c) => c.at), ['POST /model', 'DELETE /v1/voices/el1']);
  const f = calls[0].form; assert.deepEqual(['type', 'train_mode', 'visibility', 'texts'].map((k) => f.get(k)), ['tts', 'fast', 'private', 'Assalomu alaykum, doʻstlar!']); assert.ok(f.get('voices').size > 1e6);
  calls = []; assert.equal((await tts({ voice: v.id, speed: 0.9 })).status, 200); assert.equal(calls[0].h.model, 's3-pro'); assert.match(calls[0].j.reference_id, /^fa/); assert.deepEqual([calls[0].j.latency, calls[0].j.prosody.speed, calls[0].j.normalize], ['normal', 0.9, false]);
  calls = []; await call('PUT', `/api/voices/${v.id}`, { text: 'Boshqa matn.' }); assert.deepEqual(calls.map((c) => c.at.split(' ')[0]), ['POST', 'DELETE']);
  assert.equal((await call('PUT', `/api/voices/${v.id}`, { engine: 'openrouter' })).status, 400); assert.equal((await call('PUT', `/api/voices/${v.id}`, { engine: 'toString' })).status, 400);
  assert.equal((await call('GET', `/api/voices/${v.id}`)).j.engine, 'fish');
});
test('limits of each service, removal there too', async () => {
  assert.match((await add({ engine: 'openrouter', audio: sample(60) })).j.error, /30 soniya/); const long = await add({ audio: sample(100) }); assert.equal(long.status, 200);
  calls = []; assert.deepEqual((await call('DELETE', `/api/voices/${long.j.id}`)).j, { ok: true }); assert.match(calls[0].at, /^DELETE \/v1\/voices\/el/);
  mode = 'down'; assert.equal((await call('DELETE', `/api/voices/${v.id}`)).j.left, 'Fish Audio'); mode = 'ok';
  assert.equal(JSON.parse(readFileSync(join(data, 'voices', 'voices.json'), 'utf8')).length, 0); assert.ok(!(log.includes(EK) || log.includes(FK)));
  assert.deepEqual((await call('DELETE', '/api/key/fish')).j.engines, { openrouter: false, elevenlabs: true, fish: false });
});
test('a sample is measured: short, quiet, clipped, noisy', () => {
  const m = (x) => examine({ rate: R, samples: x }); const hiss = (x, a) => x.map((s) => s + a * (Math.random() - 0.5));
  assert.deepEqual([m(tone(20)).problems, m(tone(20)).hints], [[], []]); assert.match(m(tone(5)).problems[0], /qisqa/); assert.match(m(tone(10)).hints[0], /15–30/);
  assert.match(m(tone(20, 0.005)).problems[0], /past/); assert.match(m(tone(20, 0.02)).hints[0], /pastroq/); assert.match(m(tone(20, 1)).problems[0], /baland/); assert.ok(m(hiss(tone(20), 0.08)).noisy); assert.ok(!m(hiss(tone(20), 0.004)).noisy);
});
