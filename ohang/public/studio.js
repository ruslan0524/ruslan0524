// A project = a script cut into chunks. Every chunk is one request and one saved file; joining, speed, pauses, loudness, MP3 and subtitles happen here in the browser and cost nothing.
const { plan, toSrt } = await import('/text.mjs');
const { cues, finish, silence } = await import('/mix.mjs');
const { toInt16, wavHeader } = await import('/wave.mjs');
const { mp3Writer } = await import('/audio.mjs');

export const LANES = 3; // chunks are started in order, this many at a time
const WAITS = [4, 12, 30]; // seconds before the 1st, 2nd and 3rd automatic retry
const PRICE = { second: 25 * 18e-6, byte: 15e-6 }; // dollars, January 2027: Gemini 3.8 Flash TTS (25 tokens per second of sound, $18 per million), Fish Audio S3 Pro ($15 per million bytes)
const LETTERS = 14.5; // letters read per second, measured roughly
const newId = () => Array.from(crypto.getRandomValues(new Uint8Array(8)), (b) => b.toString(16).padStart(2, '0')).join('');
const hash = (s) => { let a = 0xdeadbeef, b = 0x41c6ce57; for (let i = 0; i < s.length; i++) { const c = s.charCodeAt(i); a = Math.imul(a ^ c, 2654435761); b = Math.imul(b ^ c, 1597334677); } return `${(a >>> 0).toString(36)}-${(b >>> 0).toString(36)}-${s.length}`; };
const sleep = (ms, signal) => new Promise((ok, no) => { const t = setTimeout(ok, ms); signal?.addEventListener('abort', () => { clearTimeout(t); no(new DOMException('Bekor qilindi', 'AbortError')); }, { once: true }); });
const rest = () => new Promise((ok) => setTimeout(ok)); // lets the page draw
const problem = (m, code) => Object.assign(new Error(m), { code });

export function createStudio({ fetch, voice, saved }) {
  /** Copied voices of Fish Audio and the key-free ones change speed by themselves; for the others it is done after recording. */
  const native = (id) => { const v = voice(id); return !v?.cloud || (v.own && !v.stretch); };
  const madeAt = (c, set) => (native(c.voice) ? set.speed : 1);
  const keyOf = (c, p) => hash(JSON.stringify([c.say, c.voice, p.lang, voice(c.voice)?.own ? '' : p.set.style, p.set.mood, p.set.direction, madeAt(c, p.set), voice(c.voice)?.cloud ? 0 : p.set.steps, ...(voice(c.voice)?.rev ? [voice(c.voice).rev] : [])]));

  function draft({ tab, name, text, turns, lang, set, dict }) {
    const chunks = plan(turns, { lang, dict, max: (id) => (voice(id)?.own && !voice(id).stretch ? 280 : 450) });
    return { id: newId(), v: 2, kind: 'audio', tab, name, text, lang, set: { ...set }, chunks, voices: [...new Set(chunks.map((c) => c.voice))], seconds: 0, at: Date.now() };
  }
  /** Ready chunks of an earlier version that would come out the same. A second press on an unchanged script is a wish for a new take, so then there are none. */
  function reusable(p, old) {
    const have = new Map((old?.chunks ?? []).flatMap((c, i) => (c.ready ? [[c.key, i]] : []))), hit = p.chunks.map((c) => have.get(keyOf(c, p)) ?? -1);
    return hit.every((i) => i >= 0) ? hit.map(() => -1) : hit;
  }
  /** Everything in the script is recorded exactly as it stands. */
  const done = (p, old) => old?.v === 2 && old.chunks.length === p.chunks.length && p.chunks.every((c, i) => old.chunks[i].ready && !old.chunks[i].error && old.chunks[i].key === keyOf(c, p));
  function estimate(p, old) {
    const hit = reusable(p, old), bytes = new TextEncoder(); let seconds = 0, dollars = 0, credits = 0, fresh = 0;
    p.chunks.forEach((c, i) => {
      const plain = c.say.length / LETTERS, v = voice(c.voice);
      seconds += plain / p.set.speed + (i < p.chunks.length - 1 ? silence(c.bits.at(-1).end, p.set.pause) : 0);
      if (hit[i] < 0) { fresh++; if (v?.engine === 'elevenlabs') credits += c.say.length; else if (v?.cloud) dollars += v.own ? bytes.encode(c.say).length * PRICE.byte : plain * PRICE.second; }
    });
    return { seconds, dollars, credits, fresh, chunks: p.chunks.length };
  }

  // ---------- storage
  let writing = Promise.resolve();
  const check = async (r) => { if (r.ok) return r; const j = await r.json().catch(() => ({})); throw Object.assign(problem(j.error ?? 'Ohang javob bermadi.', j.code), { wait: j.wait }); };
  const store = (p) => { if (p.temp) return; return (writing = writing.catch(() => {}).then(async () => { const it = await (await check(await fetch(`/api/history/${p.id}`, { method: 'PUT', body: JSON.stringify(p) }))).json(); saved(it, p); })); };
  const chunkBlob = async (p, i) => p.chunks[i].blob ?? (await check(await fetch(`/audio/${p.id}/${i}`))).blob();
  const keepChunk = async (p, i, blob) => { if (p.temp) p.chunks[i].blob = blob; else await check(await fetch(`/audio/${p.id}/${i}`, { method: 'PUT', body: blob })); };

  // ---------- recording
  async function request(p, c, signal, note) {
    const body = JSON.stringify({ text: c.say, voice: c.voice, lang: p.lang, ...p.set, speed: madeAt(c, p.set), format: 'wav', raw: true });
    for (let n = 0; ; n++) {
      try { return await (await check(await fetch('/api/tts', { method: 'POST', body, signal }))).blob(); }
      catch (e) {
        if (!['LIMIT', 'DOWN'].includes(e.code) || n >= WAITS.length) throw e;
        const s = Math.max(e.wait ?? 0, WAITS[n]); note(`${e.message} ${s} soniyadan keyin oʻzi qayta urinadi (${n + 1}/${WAITS.length}).`); await sleep(s * 1000, signal); note('');
      }
    }
  }
  /** Records the given chunks. One that fails is marked and the others go on, unless the trouble concerns all of them (key, money, limit, network). */
  async function record(p, list, { signal, note = () => {}, change = () => {} }) {
    const queue = [...list], stop = new AbortController(), halt = () => stop.abort(); let fatal; signal.addEventListener('abort', halt); if (signal.aborted) halt();
    for (const i of list) { p.chunks[i].error = undefined; p.chunks[i].busy = 'wait'; } change();
    const lane = async () => {
      while (queue.length && !stop.signal.aborted) {
        const i = queue.shift(), c = p.chunks[i]; c.busy = 'now'; change();
        try { const blob = await request(p, c, stop.signal, note); await keepChunk(p, i, blob); c.ready = true; c.key = keyOf(c, p); c.made = madeAt(c, p.set); await store(p); }
        catch (e) {
          if (stop.signal.aborted) return;
          c.error = e instanceof TypeError ? 'Ohang bilan aloqa uzildi.' : e.message;
          if (e instanceof TypeError || !['TEXT', 'SAMPLE', 'EMPTY', 'SLOW'].includes(e.code)) { fatal = e instanceof TypeError ? problem(c.error) : e; halt(); }
        } finally { c.busy = undefined; change(); }
      }
    };
    await Promise.all(Array.from({ length: Math.min(LANES, list.length) }, lane));
    signal.removeEventListener('abort', halt); for (const i of list) p.chunks[i].busy = undefined; note(''); change();
    if (fatal) throw fatal; if (signal.aborted) throw new DOMException('Bekor qilindi', 'AbortError');
  }
  async function reuse(p, old, hit) {
    for (const [i, from] of hit.entries()) if (from >= 0) { await keepChunk(p, i, await chunkBlob(old, from)); Object.assign(p.chunks[i], { ready: true, key: old.chunks[from].key, made: old.chunks[from].made }); }
  }

  // ---------- joining (Web Audio decodes each chunk and brings it to one sample rate)
  const playRate = (p) => (p.chunks.some((c) => native(c.voice)) ? 44100 : 24000);
  /** only: numbers of the chunks wanted. → { blob, seconds, peaks, marks, starts } */
  async function build(p, { format = 'wav', rate = playRate(p), only, progress, signal } = {}) {
    const list = (only ?? p.chunks.map((_, i) => i)).filter((i) => p.chunks[i].ready), parts = [], marks = [], starts = [], peaks = [], mp3 = format === 'mp3' && mp3Writer(rate); let n = 0;
    if (!list.length) throw problem('Hali tayyor boʻlak yoʻq.');
    const add = (x) => { n += x.length; if (mp3) parts.push(...mp3.add(x)); else parts.push(toInt16(x)); for (let i = 0; i < x.length; i += Math.round(rate / 20)) { let m = 0; for (let j = i; j < Math.min(x.length, i + rate / 20); j += 6) m = Math.max(m, Math.abs(x[j])); peaks.push(m); } };
    for (const [k, i] of list.entries()) {
      signal?.throwIfAborted();
      const c = p.chunks[i], buf = await new OfflineAudioContext(1, 1, rate).decodeAudioData(await (await chunkBlob(p, i)).arrayBuffer());
      const r = finish(buf.getChannelData(0), rate, c.bits, { speed: p.set.speed / (c.made || 1), pause: p.set.pause, cut: p.set.cut, even: p.set.even }), at = n / rate;
      starts.push({ i, at }); marks.push(...r.marks.map((m) => ({ start: m.start + at, end: m.end + at, text: m.text }))); add(r.samples);
      if (k < list.length - 1) add(new Float32Array(Math.round(rate * silence(c.bits.at(-1).end, p.set.pause))));
      progress?.((k + 1) / list.length); await rest();
    }
    if (mp3) parts.push(...mp3.end()); else parts.unshift(wavHeader(n * 2, rate));
    return { blob: new Blob(parts, { type: mp3 ? 'audio/mpeg' : 'audio/wav' }), seconds: n / rate, peaks, marks, starts };
  }
  const subtitles = (marks) => toSrt(cues(marks));

  return { draft, done, estimate, reusable, reuse, record, store, build, subtitles };
}
