// The phone app has no server: this file answers the page's requests itself. Recordings, voices and the key stay in the app's own storage.
import { Capacitor } from '@capacitor/core';
import { Directory, Filesystem } from '@capacitor/filesystem';
import { Share } from '@capacitor/share';
import { encode } from '../audio.mjs';
import { CLOUD_VOICES, checkKey, providerOf, speakCloud } from '../cloud.mjs';
import { Bad, MAX_TEXT, cloneJob, projectJob, publicClone, speechJob } from '../job.mjs';
import { LANGS } from '../text.mjs';
import { wav } from '../wave.mjs';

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

/** One chunk of speech → a WAV response. */
async function speech(b, signal = new AbortController().signal) {
  const j = speechJob(b, { key, clones }), { msg } = j, samples = {};
  for (const id of j.own) samples[id] = { audio: await base64(await get(`sample:${id}`)), text: clones.find((c) => c.id === id).text };
  let clips; try { clips = await speakCloud({ key, parts: msg.parts, samples, speed: msg.speed, style: msg.cloud, copyStyle: msg.copyStyle, signal }); }
  catch (e) { if (signal.aborted) throw new DOMException('Bekor qilindi', 'AbortError'); throw e; }
  const sound = clips.length === 1 ? wav(clips[0].samples, clips[0].rate) : encode({ clips, format: 'wav' }).audio;
  return new Response(new Blob([sound], { type: TYPE.wav }));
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
  if (at === 'POST /api/tts') return speech(json(), signal);
  const p = /^\/(api\/history|audio)\/([0-9a-f]{16})(?:\/(\d{1,4}))?$/.exec(path), saved = p && items.find((i) => i.id === p[2]);
  if (method === 'PUT' && p?.[1] === 'api/history' && !p[3]) {
    const it = projectJob(json(), p[2], saved?.at), next = saved ? items.map((i) => (i === saved ? it : i)) : [it, ...items];
    await put('history', next); items = next; return reply(it);
  }
  if (method === 'PUT' && p?.[3] && saved) { await put(`audio:${p[2]}/${+p[3]}`, body); return reply({ ok: true }); }
  const m = /^DELETE \/api\/(voices|history)\/([\w-]+)$/.exec(at);
  if (m?.[1] === 'voices') { const next = clones.filter((c) => c.id !== m[2]); await put('voices', next); clones = next; await del(`sample:${m[2]}`); return reply({ ok: true }); }
  if (m?.[1] === 'history') { const old = items.find((i) => i.id === m[2]), next = items.filter((i) => i !== old); await put('history', next); items = next; await del(`audio:${m[2]}`); for (const n of old?.chunks?.keys() ?? []) await del(`audio:${m[2]}/${n}`); return reply({ ok: true }); }
  throw new Bad('Topilmadi.', 404);
}

const open = new Map(); // one address per sound, the last few kept
window.ohang = {
  async fetch(path, opts) {
    if (path.startsWith('blob:')) return window.fetch(path, opts);
    if (/^\/audio\//.test(path) && !opts?.method) { const b = await get(`audio:${path.slice(7)}`); return b ? new Response(b) : reply({ error: 'Bu boʻlakning ovozi topilmadi.' }, 404); }
    try { return await route(path, opts); } catch (e) { if (e.name === 'AbortError') throw e; return reply({ error: e instanceof Bad || typeof e.code === 'string' ? e.message : 'Ilovada xato.', code: e.code, wait: e.wait }, e.status ?? 500); }
  },
  async url(path) {
    if (open.has(path)) return open.get(path);
    const blob = await get(path.replace(/^\/(audio|sample)\//, '$1:')); if (!blob) return '';
    const u = URL.createObjectURL(blob); open.set(path, u);
    if (open.size > 6) { const [old, was] = open.entries().next().value; URL.revokeObjectURL(was); open.delete(old); }
    return u;
  },
  /** Hands a finished file to the phone: save it, or send it to a video editor. Written in slices, a long WAV would not fit through at once. */
  async save(blob, name) {
    if (!Capacitor.isNativePlatform()) { const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: name }); return a.click(); }
    const file = { path: name, directory: Directory.Cache }, step = 3 * 1024 * 1024; // a multiple of 3 keeps base64 slices joinable
    await Filesystem.writeFile({ ...file, data: await base64(blob.slice(0, step)) });
    for (let at = step; at < blob.size; at += step) await Filesystem.appendFile({ ...file, data: await base64(blob.slice(at, at + step)) });
    const { uri } = await Filesystem.getUri(file); await Share.share({ title: name, files: [uri] }).catch(() => {}); // closing the share sheet is not an error
  },
  async saved(it) { return get(`audio:${it.id}`); },
};
await import('../public/app.js');
