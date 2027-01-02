// The key-based voices against a stand-in for OpenRouter and Google. No real key, no costs.
import test, { after, before } from 'node:test'; import assert from 'node:assert/strict';
import { spawn } from 'node:child_process'; import { mkdtempSync, rmSync } from 'node:fs'; import { createServer } from 'node:http'; import { Mp3Encoder } from '@breezystack/lamejs'; import { wav as toWav } from '../wave.mjs'; import { tmpdir } from 'node:os'; import { join } from 'node:path';
const OR = `sk-or-v1-${'a'.repeat(40)}`, GG = `AIza${'b'.repeat(35)}`, data = mkdtempSync(join(tmpdir(), 'ohang-'));
let p, base, fake, log = '', calls = [], mode = 'ok';
const pcm = () => { const b = Buffer.alloc(48000); for (let i = 0; i < 24000; i++) b.writeInt16LE(Math.round(8000 * Math.sin(i / 12)), i * 2); return b; };
const wav = () => { const h = Buffer.alloc(44); h.write('RIFF', 0); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(1, 22); h.writeUInt32LE(24000, 24); h.writeUInt16LE(16, 34); h.write('data', 36); h.writeUInt32LE(48000, 40); return Buffer.concat([h, pcm()]); };
const mp3 = () => { const e = new Mp3Encoder(1, 44100, 96), x = Int16Array.from({ length: 44100 }, (_, i) => 8000 * Math.sin(i / 20)); return Buffer.concat([Buffer.from(e.encodeBuffer(x)), Buffer.from(e.flush())]); };
const sample = (sec, amp = 0.3) => Buffer.from(toWav(Float32Array.from({ length: sec * 24000 }, (_, i) => amp * Math.sin(i / 20)), 24000)).toString('base64');
before(async () => {
  fake = createServer(async (q, r) => {
    let b = ''; for await (const c of q) b += c; const j = b && JSON.parse(b); calls.push({ url: q.url, auth: q.headers.authorization ?? q.headers['x-goog-api-key'], j });
    const end = (s, v, t = 'application/json') => { r.writeHead(s, { 'content-type': t }); r.end(v); };
    if (q.url === '/key') return end(q.headers.authorization === `Bearer ${OR}` ? 200 : 401, '{}');
    if (q.url.startsWith('/models?')) return end(200, '{}');
    if (mode === '402') return end(402, '{}');
    if (mode === '429' && !`${q.url} ${j.model}`.includes('lite')) return end(429, '{}');
    if (mode === 'cap') return end(403, '{"error":{"message":"Key limit exceeded"}}');
    if (mode === 'busy') { r.setHeader('retry-after', '7'); return end(429, '{}'); }
    if (mode === 'hang') return;
    if (j.input_references) return mode === 'nosample' ? end(400, '{}') : end(200, mp3(), 'audio/mpeg');
    if (q.url === '/audio/speech') return mode === 'plain' && j.instructions ? end(400, '{}') : end(200, pcm(), 'audio/pcm;rate=24000;channels=1');
    end(200, JSON.stringify({ candidates: [{ content: { parts: [{ inlineData: { mimeType: 'audio/wav', data: wav().toString('base64') } }] } }] }));
  }).listen(0, '127.0.0.1'); await new Promise((ok) => fake.on('listening', ok));
  const u = `http://127.0.0.1:${fake.address().port}`;
  p = spawn(process.execPath, [join(import.meta.dirname, '../server.mjs'), '--port', '0'], { env: { ...process.env, OHANG_DATA: data, OHANG_OPENROUTER_URL: u, OHANG_GEMINI_URL: u } });
  p.stderr.on('data', (d) => { log += d; }); base = await new Promise((ok, no) => { p.stdout.on('data', (d) => { log += d; const m = /http:\S+/.exec(d); if (m) ok(m[0]); }); p.on('exit', no); });
});
after(() => { p.kill(); fake.closeAllConnections(); fake.close(); rmSync(data, { recursive: true, force: true }); });
const key = (k) => fetch(`${base}/api/key`, { method: 'PUT', body: JSON.stringify({ key: k }) });
const tts = (o, opt) => fetch(`${base}/api/tts`, { method: 'POST', body: JSON.stringify({ lang: 'uz', voice: 'Sulafat', text: 'Assalomu alaykum!', ...o }), ...opt });
test('key: needed, checked, never shown', async () => {
  assert.equal((await tts()).status, 400);
  for (const k of ['x', `sk-${'q'.repeat(40)}`, `sk-or-v1-${'z'.repeat(40)}`]) assert.equal((await key(k)).status, 400);
  assert.deepEqual(await (await key(` ${OR} `)).json(), { key: 'openrouter' });
  assert.ok(!(await (await fetch(`${base}/api/state`)).text()).includes(OR.slice(0, 12)));
});
test('OpenRouter request in Uzbek', async () => {
  calls = []; const r = await tts(); assert.equal(r.status, 200); assert.equal(r.headers.get('content-type'), 'audio/mpeg');
  assert.equal(calls.length, 1); const { j, auth } = calls[0];
  assert.equal(auth, `Bearer ${OR}`); assert.deepEqual([j.model, j.voice, j.response_format, j.input], ['google/gemini-3.8-flash-tts', 'Sulafat', 'pcm', 'Assalomu alaykum!']); assert.match(j.instructions, /Uzbek/);
});
test('route without instructions, busy model, empty account', async () => {
  mode = 'plain'; assert.equal((await tts()).status, 200);
  mode = '429'; calls = []; assert.equal((await tts()).status, 200); assert.match(calls.at(-1).j.model, /lite/);
  mode = '402'; const r = await tts(); assert.equal(r.status, 500); assert.match((await r.json()).error, /mablagʻ/); mode = 'ok';
});
test('dialogue keeps speakers apart, mixed kinds are refused', async () => {
  calls = []; assert.equal((await tts({ turns: [{ voice: 'Kore', text: 'Salom! Qalaysiz? Ishlaringiz yaxshimi bugun?' }, { voice: 'Puck', text: 'Yaxshi, rahmat.' }] })).status, 200);
  assert.deepEqual(calls.map((c) => c.j.voice).sort(), ['Kore', 'Puck']);
  assert.equal((await tts({ lang: 'de', turns: [{ voice: 'Kore', text: 'Hallo' }, { voice: 'F1', text: 'Hallo' }] })).status, 400);
});
test('copy of a voice: consent, quality, request, dialogue with other voices, removal', async () => {
  const add = (o) => fetch(`${base}/api/voices`, { method: 'POST', body: JSON.stringify({ name: ' Mening  ovozim ', text: 'Salom!', consent: true, audio: sample(10), ...o }) });
  for (const o of [{ consent: 'true' }, { consent: undefined }, { name: ' ' }, { audio: sample(3) }, { audio: sample(40) }, { audio: sample(10, 0.001) }, { audio: sample(10, 1) }, { audio: 'zz' }, { audio: undefined }]) assert.equal((await add(o)).status, 400, JSON.stringify(o).slice(0, 60));
  const v = await (await add()).json(); assert.equal(v.name, 'Mening ovozim'); assert.match(v.id, /^own-[0-9a-f]{16}$/);
  const st = await (await fetch(`${base}/api/state`)).json(); assert.ok(st.voices.some((x) => x.id === v.id && x.own && x.text === undefined));
  calls = []; const r = await tts({ voice: v.id, text: 'Dars soat 18:30 da. 5-yanvar!', speed: 0.9, format: 'wav' }); assert.equal(r.status, 200);
  const out = Buffer.from(await r.arrayBuffer()); assert.equal(out.readUInt32LE(24), 44100); assert.ok(Math.abs(out.length / 88200 - 1) < 0.15);
  const { j } = calls[0]; assert.equal(j.model, 'fish-audio/s3-pro'); assert.equal(j.speed, 0.9); assert.equal(j.instructions, undefined); assert.equal(j.input, 'Dars soat oʻn sakkiz oʻttiz da. beshinchi yanvar!');
  assert.equal(j.input_references[0].input_audio.data, `data:audio/wav;base64,${sample(10)}`); assert.equal(j.input_references[1].text, 'Salom!');
  assert.equal((await tts({ turns: [{ voice: 'Kore', text: 'Salom!' }, { voice: v.id, text: 'Vaalaykum assalom!' }] })).status, 200);
  mode = 'nosample'; assert.match((await (await tts({ voice: v.id })).json()).error, /namuna/); mode = 'ok';
  await key(GG); assert.match((await (await tts({ voice: v.id })).json()).error, /OpenRouter/); await key(OR);
  assert.equal((await fetch(`${base}/sample/${v.id}`)).status, 200); assert.equal((await fetch(`${base}/api/voices/${v.id}`, { method: 'DELETE' })).status, 200);
  assert.equal((await fetch(`${base}/sample/${v.id}`)).status, 404); assert.equal((await tts({ voice: v.id })).status, 400);
});
test('style, mood and note reach the voice; a copied voice gets only mood and note', async () => {
  calls = []; await tts({ style: 'reels', mood: 'quvnoq', direction: ' Oxirini\n sekin ayt ' }); assert.match(calls[0].j.instructions, /energetic.*Uzbek.*cheerful.*note: Oxirini sekin ayt/);
  assert.equal((await tts({ mood: 'yoq' })).status, 400); assert.equal((await tts({ style: 'toString' })).status, 400);
});
test('errors say what to do and whether waiting helps', async () => {
  const fail = async (m) => { mode = m; const j = await (await tts()).json(); mode = 'ok'; return j; };
  let e = await fail('402'); assert.equal(e.code, 'MONEY'); e = await fail('cap'); assert.equal(e.code, 'CAP'); assert.match(e.error, /chegara/); e = await fail('busy'); assert.deepEqual([e.code, e.wait], ['LIMIT', 7]);
});
test('project: saved, chunk stored, renamed, removed; strange input refused', async () => {
  const id = 'ab'.repeat(8), put = (path, b) => fetch(base + path, { method: 'PUT', body: b }), item = { name: 'Reels', text: 'Salom!', lang: 'uz', set: { speed: 9 }, extra: 1, chunks: [{ text: 'Salom!', say: 'Salom!', voice: 'Kore', bits: [{ text: 'Salom!', say: 'Salom!', end: 's' }] }] };
  const it = await (await put(`/api/history/${id}`, JSON.stringify(item))).json(); assert.deepEqual([it.v, it.name, it.set.speed, it.extra, it.chunks[0].ready], [2, 'Reels', 1.6, undefined, false]);
  const sound = Buffer.from(await (await tts({ raw: true, format: 'wav' })).arrayBuffer()); assert.equal(sound.length, 48044); // untouched: one second as it came
  assert.equal((await put(`/audio/${id}/0`, sound)).status, 200); assert.equal((await (await fetch(`${base}/audio/${id}/0`)).arrayBuffer()).byteLength, 48044);
  await put(`/api/history/${id}`, JSON.stringify({ ...item, name: 'Yangi' })); const list = (await (await fetch(`${base}/api/history`)).json()).filter((x) => x.id === id); assert.deepEqual(list.map((x) => [x.name, x.at]), [['Yangi', it.at]]);
  assert.equal((await put(`/audio/${id}/1`, 'not sound')).status, 400); assert.equal((await put(`/audio/${'cd'.repeat(8)}/0`, sound)).status, 404); assert.equal((await put(`/api/history/${id}`, '{"chunks":[]}')).status, 400);
  assert.equal((await fetch(`${base}/api/history/${id}`, { method: 'DELETE' })).status, 200); assert.equal((await fetch(`${base}/audio/${id}/0`)).status, 404);
});
test('closing the page stops paid requests', async () => {
  mode = 'hang'; calls = []; const c = new AbortController(), text = 'Bu juda uzun matn boʻlib, undan koʻp boʻlak chiqadi. '.repeat(100);
  const r = await fetch(`${base}/api/speech`, { method: 'POST', signal: c.signal, body: JSON.stringify({ lang: 'uz', voice: 'Kore', text }) }); await new Promise((ok) => setTimeout(ok, 200)); c.abort(); await r.body.cancel().catch(() => {});
  await new Promise((ok) => setTimeout(ok, 200)); assert.equal(calls.length, 3); mode = 'ok'; assert.equal((await tts()).status, 200); assert.equal(calls.length, 4);
});
test('Google key, then removal; the key is in no log', async () => {
  assert.deepEqual(await (await key(GG)).json(), { key: 'gemini' }); calls = [];
  assert.equal((await tts()).status, 200); assert.equal(calls[0].url, '/models/gemini-3.8-flash-tts:generateContent'); assert.match(calls[0].j.contents[0].parts[0].speech_metadata.style, /Uzbek/);
  await fetch(`${base}/api/key`, { method: 'DELETE' }); assert.equal((await tts()).status, 400); assert.ok(!log.includes(OR) && !log.includes(GG));
});
