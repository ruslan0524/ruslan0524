// Copied voices. Each service is one entry here; to add another, write the same functions and a line in ENGINES.
//   check(key)                    → throws when the key does not work, otherwise { note? }
//   create({ key, name, lang, text, wav, noisy }) → the voice's id at the service (services that keep voices)
//   remove({ key, remote })       → deletes it there
//   speak({ key, sample, text, lang, style, speed, signal }) → { rate, samples }
// Request shapes follow the services' own SDKs: @elevenlabs/elevenlabs-js 2.86, fish-audio 0.23, and OpenRouter's speech guide.
import { net, readMp3, refuse, say } from './http.mjs';
import { readPcm } from './wave.mjs';
const env = globalThis.process?.env ?? {};
const OR = env.OHANG_OPENROUTER_URL || 'https://openrouter.ai/api/v1';
const EL = env.OHANG_ELEVENLABS_URL || 'https://api.elevenlabs.io';
const FA = env.OHANG_FISH_URL || 'https://api.fish.audio';
const ok = async (res, name) => { if (!res.ok) throw Object.assign(await refuse(res, name), { status: res.status }); return res; };
const quick = () => AbortSignal.timeout(20000), slow = () => AbortSignal.timeout(120000);
const json = { 'content-type': 'application/json' };
const mp3 = async (res) => { const s = await readMp3(new Uint8Array(await res.arrayBuffer())); if (!s) throw say('Ovoz xizmati boʻsh javob qaytardi.', 'EMPTY'); return s; };
const file = (bytes) => new File([bytes], 'namuna.wav', { type: 'audio/wav' });
const directed = (style, text) => (style ? `[${style}] ${text}` : text); // both services take directions in square brackets

/** Nothing is stored there: the sample and its transcript travel with every request. */
const openrouter = {
  name: 'OpenRouter', model: 'fish-audio/s3-pro', max: 30,
  async speak({ key, sample, text, style, speed, signal }) {
    const input_references = [{ type: 'input_audio', input_audio: { data: `data:audio/wav;base64,${sample.audio}` } }]; if (sample.text) input_references.push({ type: 'text', text: sample.text });
    return mp3(await ok(await net(`${OR}/audio/speech`, { method: 'POST', signal, headers: { ...json, authorization: `Bearer ${key}` }, body: JSON.stringify({ model: this.model, input: text, response_format: 'mp3', speed, ...(style && { instructions: style }), input_references }) }), this.name));
  },
};

/** Instant voice cloning; Eleven v4 lists Uzbek among its languages. It has no speed setting, the page changes the speed itself. */
const elevenlabs = {
  name: 'ElevenLabs', model: 'eleven_v4', max: 120, stored: true, stretch: true, h: (key) => ({ 'xi-api-key': key }),
  async check(key) {
    const res = await net(`${EL}/v1/user/subscription`, { headers: this.h(key), signal: quick() });
    if (!res.ok) { const e = await refuse(res, this.name); if (/ruxsat yetishmaydi/.test(e.message)) return {}; throw e; } // a key limited to speech and voices may not read the account
    const s = await res.json().catch(() => ({}));
    return s.can_use_instant_voice_cloning === false ? { note: 'Kalit ishlaydi, lekin tarifingizda ovozdan nusxa olish yoʻq. Pullik tarif kerak.' } : { note: Number.isFinite(s.character_limit) ? `Qolgan kredit: ${Math.max(0, s.character_limit - s.character_count).toLocaleString('de')}` : undefined };
  },
  async create({ key, name, wav, noisy }) {
    const f = new FormData(); f.append('name', name); f.append('files', file(wav)); f.append('remove_background_noise', String(!!noisy)); // on a clean sample this makes the copy worse
    const r = await (await ok(await net(`${EL}/v1/voices/add`, { method: 'POST', headers: this.h(key), body: f, signal: slow() }), this.name)).json();
    if (!r.voice_id) throw say('ElevenLabs ovoz raqamini qaytarmadi.', 'EMPTY');
    if (r.requires_verification) { await this.remove({ key, remote: r.voice_id }).catch(() => {}); throw say('ElevenLabs bu ovoz uchun egasini tasdiqlashni soʻrayapti. Ovozni elevenlabs.io saytida tasdiqlab qoʻshing.', 'PLAN'); }
    return r.voice_id;
  },
  async remove({ key, remote }) { await ok(await net(`${EL}/v1/voices/${remote}`, { method: 'DELETE', headers: this.h(key), signal: quick() }), this.name); },
  async speak({ key, sample, text, lang, style, signal }) {
    return mp3(await ok(await net(`${EL}/v1/text-to-speech/${sample.remote}?output_format=mp3_44100_128`, { method: 'POST', signal, headers: { ...json, ...this.h(key) }, body: JSON.stringify({ text: directed(style, text), model_id: this.model, language_code: lang, voice_settings: { stability: 0.5, similarity_boost: 0.9 } }) }), this.name));
  },
};

/** The same model as through OpenRouter, but the voice is prepared once from up to two minutes and the sound comes back uncompressed. */
const fish = {
  name: 'Fish Audio', model: 's3-pro', max: 120, stored: true, h: (key) => ({ authorization: `Bearer ${key}` }),
  async check(key) { const r = await (await ok(await net(`${FA}/wallet/self/api-credit`, { headers: this.h(key), signal: quick() }), this.name)).json().catch(() => ({})); return { note: r.credit === undefined ? undefined : `Balans: ${Number(r.credit).toFixed(2)} dollar` }; },
  async create({ key, name, text, wav, noisy }) {
    const f = new FormData(); for (const [k, v] of Object.entries({ type: 'tts', title: name, train_mode: 'fast', visibility: 'private', enhance_audio_quality: String(!!noisy) })) f.append(k, v);
    f.append('voices', file(wav)); if (text) f.append('texts', text);
    const r = await (await ok(await net(`${FA}/model`, { method: 'POST', headers: this.h(key), body: f, signal: slow() }), this.name)).json();
    if (!r._id || r.state === 'failed') throw say('Fish Audio bu namunadan ovoz tayyorlay olmadi. Boshqa namuna yozib koʻring.', 'SAMPLE'); return r._id;
  },
  async remove({ key, remote }) { await ok(await net(`${FA}/model/${remote}`, { method: 'DELETE', headers: this.h(key), signal: quick() }), this.name); },
  async speak({ key, sample, text, lang, style, speed, signal }) {
    const res = await ok(await net(`${FA}/v1/tts`, { method: 'POST', signal, headers: { ...json, ...this.h(key), model: this.model }, body: JSON.stringify({ text: directed(style, text), reference_id: sample.remote, format: 'wav', sample_rate: 44100, latency: 'normal', normalize: lang !== 'uz', prosody: { speed } }) }), this.name); // Uzbek numbers are already words
    const s = readPcm(new Uint8Array(await res.arrayBuffer())); if (!s) throw say('Ovoz xizmati boʻsh javob qaytardi.', 'EMPTY'); return s;
  },
};

export const ENGINES = { openrouter, elevenlabs, fish };
/** The service a voice belongs to; voices saved before there was a choice go through OpenRouter. */
export const engineOf = (v) => v.engine ?? 'openrouter';

/** One piece in a copied voice. sample: { engine, key, audio?, text?, remote? }. A broken connection is tried once more. */
export async function speakCopy({ sample, text, lang, style, speed, signal, limit }) {
  const e = ENGINES[sample.engine];
  for (let n = 0; ; n++) {
    try { return await e.speak({ key: sample.key, sample, text, lang, style, speed, signal: limit(signal) }); }
    catch (x) {
      if (x.status === 404 && e.stored) throw say(`Bu ovoz ${e.name} hisobida topilmadi. «Ovozim» boʻlimida uni qayta ulang.`, 'SAMPLE');
      if (x.status === 400 && !e.stored) throw say('Xizmat bu namunani yoki matnni qabul qilmadi. Boshqa namuna yozib koʻring.', 'SAMPLE');
      if (!['DOWN', 'EMPTY'].includes(x.code) || n) throw x;
    }
  }
}
/** Registers the voice at its service if that one keeps voices. Returns what has to be remembered. */
export async function enroll(voice, wav, key) {
  const e = ENGINES[engineOf(voice)]; if (!key) throw say(`Avval ${e.name} kalitini ulang.`, 'KEY');
  if (voice.seconds > e.max + 1) throw say(`${e.name} uchun namuna ${e.max} soniyadan oshmasin.`, 'SAMPLE');
  return e.stored ? { remote: await e.create({ key, name: voice.name, lang: voice.lang, text: voice.text, wav, noisy: voice.noisy }) } : { remote: undefined };
}
export async function forget(voice, key) { const e = ENGINES[engineOf(voice)]; if (e.stored && voice.remote && key) await e.remove({ key, remote: voice.remote }); }
