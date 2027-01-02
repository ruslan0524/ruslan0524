// The phone app has no server: this file answers the page's requests itself. Recordings, voices and the key stay in the app's own storage.
import { Capacitor } from '@capacitor/core';
import { Directory, Filesystem } from '@capacitor/filesystem';
import { Share } from '@capacitor/share';
import { encode } from '../audio.mjs';
import { CLOUD_VOICES, checkKey, providerOf, speakCloud } from '../cloud.mjs';
import { Bad, MAX_TEXT, cloneJob, newId, publicClone, speechJob } from '../job.mjs';
import { LANGS } from '../text.mjs';

// ---------- storage
const db = await new Promise((ok, no) => { const r = indexedDB.open('ohang', 1); r.onupgradeneeded = () => r.result.createObjectStore('kv'); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
const act = (mode, f) => new Promise((ok, no) => { const t = db.transaction('kv', mode), r = f(t.objectStore('kv')); t.oncomplete = () => ok(r.result); t.onerror = t.onabort = () => no(new Bad('Telefon xotirasida joy yetmadi.')); });
const get = (k) => act('readonly', (s) => s.get(k)), put = (k, v) => act('readwrite', (s) => s.put(v, k)), del = (k) => act('readwrite', (s) => s.delete(k));
navigator.storage?.persist?.().catch(() => {});
let items = (await get('history')) ?? [], clones = (await get('voices')) ?? [], key = (await get('key')) ?? '';

const TYPE = { mp3: 'audio/mpeg', wav: 'audio/wav' };
const base64 = (blob) => new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result.slice(r.result.indexOf(',') + 1)); r.onerror = () => no(r.error); r.readAsDataURL(blob); });
const reply = (v, status = 200) => new Response(JSON.stringify(v), { status, headers: { 'content-type': 'application/json' } });
const keyKind = () => (key ? providerOf(key) : null);

async function speech(b, outer) {
  const j = speechJob(b, { key, clones }), { msg } = j, samples = {}, stop = new AbortController();
  for (const id of j.own) samples[id] = { audio: await base64(await get(`sample:${id}`)), text: clones.find((c) => c.id === id).text };
  const halt = () => stop.abort(); outer?.addEventListener('abort', halt);
  const text = new TextEncoder();
  return new Response(new ReadableStream({
    async start(c) {
      const line = (o) => { try { c.enqueue(text.encode(`${JSON.stringify(o)}\n`)); } catch { /* page stopped listening */ } };
      try {
        if (outer?.aborted) halt();
        const clips = await speakCloud({ key, parts: msg.parts, samples, speed: msg.speed, style: msg.cloud, signal: stop.signal, onProgress: (p) => line({ progress: p * 0.95 }) });
        const d = encode({ clips, format: msg.format }), it = { id: msg.id, kind: 'audio', text: j.text, voices: j.voices, lang: msg.lang, format: msg.format, seconds: d.seconds, bytes: d.audio.length, at: Date.now() };
        if (stop.signal.aborted) throw new Error('Bekor qilindi');
        await put(`audio:${it.id}`, new Blob([d.audio], { type: TYPE[it.format] })); const next = [it, ...items]; await put('history', next); items = next;
        line({ item: it });
      } catch (e) { line({ error: e.message, code: e.code }); }
      outer?.removeEventListener('abort', halt); if (outer?.aborted) c.error(new DOMException('Bekor qilindi', 'AbortError')); else c.close();
    },
  }));
}

async function route(path, { method = 'GET', body, signal } = {}) {
  const at = `${method} ${path}`, json = () => JSON.parse(body);
  if (at === 'GET /api/state') return reply({ voices: [...clones.map(publicClone), ...CLOUD_VOICES.map((v) => ({ ...v, cloud: true }))], key: keyKind(), langs: LANGS, ready: { tts: true, asr: true }, maxText: MAX_TEXT });
  if (at === 'GET /api/history') return reply(items);
  if (at === 'PUT /api/key') {
    const v = String(json().key).trim(); try { await checkKey(v); } catch (e) { throw new Bad(e.message); }
    await put('key', v); key = v; return reply({ key: keyKind() });
  }
  if (at === 'DELETE /api/key') { await del('key'); key = ''; return reply({ key: null }); }
  if (at === 'POST /api/voices') {
    const { voice, bytes } = cloneJob(json()), next = [voice, ...clones];
    await put(`sample:${voice.id}`, new Blob([bytes], { type: TYPE.wav })); await put('voices', next); clones = next; return reply(publicClone(voice));
  }
  if (at === 'POST /api/speech') return speech(json(), signal);
  const m = /^DELETE \/api\/(voices|history)\/([\w-]+)$/.exec(at);
  if (m?.[1] === 'voices') { const next = clones.filter((c) => c.id !== m[2]); await put('voices', next); clones = next; await del(`sample:${m[2]}`); return reply({ ok: true }); }
  if (m?.[1] === 'history') { const next = items.filter((i) => i.id !== m[2]); await put('history', next); items = next; await del(`audio:${m[2]}`); return reply({ ok: true }); }
  throw new Bad('Topilmadi.', 404);
}

const open = new Map(); // one address per sound, the last few kept
const slug = (t) => t.replace(/[^\p{L}\p{N}]+/gu, ' ').trim().slice(0, 40).trim() || 'ohang';
window.ohang = {
  async fetch(path, opts) {
    if (path.startsWith('blob:')) return window.fetch(path, opts);
    if (/^\/audio\//.test(path)) return new Response(await get(`audio:${path.slice(7)}`));
    try { return await route(path, opts); } catch (e) { return reply({ error: e instanceof Bad || e.code ? e.message : 'Ilovada xato.' }, e.status ?? 500); }
  },
  async url(path) {
    if (open.has(path)) return open.get(path);
    const blob = await get(path.replace(/^\/(audio|sample)\//, '$1:')); if (!blob) return '';
    const u = URL.createObjectURL(blob); open.set(path, u);
    if (open.size > 6) { const [old, was] = open.entries().next().value; URL.revokeObjectURL(was); open.delete(old); }
    return u;
  },
  async share(it) {
    const blob = await get(`audio:${it.id}`), name = `${slug(it.text)}.${it.format}`;
    if (!Capacitor.isNativePlatform()) { const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: name }); return a.click(); }
    const { uri } = await Filesystem.writeFile({ path: name, data: await base64(blob), directory: Directory.Cache });
    await Share.share({ title: name, files: [uri] }).catch(() => {}); // closing the share sheet is not an error
  },
};
await import('../public/app.js');
