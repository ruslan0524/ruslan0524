// Natural voices through Gemini text to speech, with the user's own key: from OpenRouter ("sk-or-…") or from Google AI Studio.
import { readPcm } from './wave.mjs';
const env = globalThis.process?.env ?? {};
const OR = env.OHANG_OPENROUTER_URL || 'https://openrouter.ai/api/v1';
const GG = env.OHANG_GEMINI_URL || 'https://generativelanguage.googleapis.com/v1beta';
const MODELS = ['gemini-3.8-flash-tts', 'gemini-3.8-flash-lite-tts']; // the more expressive one first; the other has its own quota
const COPY = 'fish-audio/s3-pro'; // speaks with the voice of a short sample sent along with each request
export const CLOUD_VOICES = [['Sulafat', 'ayol'], ['Kore', 'ayol'], ['Achernar', 'ayol'], ['Zephyr', 'ayol'], ['Leda', 'ayol'], ['Aoede', 'ayol'], ['Charon', 'erkak'], ['Puck', 'erkak'], ['Orus', 'erkak'], ['Algieba', 'erkak'], ['Iapetus', 'erkak'], ['Achird', 'erkak']].map(([id, gender]) => ({ id, name: id, gender }));
export const STYLES = {
  suhbat: 'relaxed and conversational, like talking to a friend across the table, with natural pauses and a light smile',
  ustoz: 'like a kind and patient teacher speaking to one student, clearly articulated, with natural pauses',
  hikoya: 'like a warm storyteller, expressive, letting the important moments breathe',
  yangilik: 'like a serious news presenter, composed, clear and confident, with firm sentence endings',
  reels: 'like an energetic short-video creator, bright and punchy, hooking the listener from the first word, still clearly articulated',
  reklama: 'like a premium commercial voice-over, warm, persuasive and confident, letting the key words shine',
};
export const MOODS = { oddiy: '', quvnoq: 'cheerful and smiling', hayajonli: 'excited, full of wonder', samimiy: 'sincere and warm', jiddiy: 'serious and weighty', sirli: 'mysterious, in a lowered voice', gamgin: 'sad and quiet' };
const LANG = { uz: 'native Uzbek pronunciation as spoken in Tashkent, no Turkish or Russian accent', de: 'native standard German pronunciation', en: 'native English pronunciation', ru: 'native Russian pronunciation', tr: 'native Turkish pronunciation' };
const pace = (s) => (s < 0.8 ? 'very slow, for beginners' : s < 0.95 ? 'slow and unhurried' : s <= 1.1 ? 'calm, natural speed, never rushed' : 'lively and a little faster');
const wish = ({ mood, direction }) => [MOODS[mood] && `mood: ${MOODS[mood]}`, direction && `director's note: ${direction}`].filter(Boolean).join('; ');
export const styleOf = (o) => [STYLES[o.style], LANG[o.lang] ?? 'native pronunciation', `pace: ${pace(o.speed)}`, wish(o)].filter(Boolean).join('; ');
/** A copied voice keeps the manner of its sample; only a chosen mood or note is passed on. */
export const copyStyleOf = wish;
export const providerOf = (key) => (/^sk-or-[\w-]{20,}$/.test(key) ? 'openrouter' : /^[\w.-]{30,200}$/.test(key) && !key.startsWith('sk-') ? 'gemini' : null);

const say = (m, code, wait) => Object.assign(new Error(m), { code, wait });
/** What went wrong, in the user's words. code: KEY, MONEY and CAP need the user; LIMIT and DOWN pass by themselves, `wait` is how many seconds the service asked for. */
async function refuse(res, provider) {
  const { status } = res, t = (await res.text().catch(() => '')).slice(0, 2000), after = Number(res.headers.get('retry-after')), wait = after > 0 ? Math.min(60, after) : undefined, or = provider === 'openrouter';
  if (status === 401 || /API_KEY_INVALID/.test(t)) return say('API kalit notoʻgʻri yoki oʻchirilgan. Kalitni qaytadan kiriting.', 'KEY');
  if (status === 402) return say('OpenRouter hisobida mablagʻ yetmadi. openrouter.ai/settings/credits sahifasida toʻldiring.', 'MONEY');
  if (status === 403) return /limit/i.test(t) ? say('Shu kalit uchun belgilangan xarajat chegarasi tugadi. OpenRouter sozlamalarida chegarani oshiring.', 'CAP') : say('Xizmat soʻrovni rad etdi: kalitda ruxsat yoʻq yoki matn qoidalarga toʻgʻri kelmadi.', 'KEY');
  if (status === 429) return say(or ? 'OpenRouter limiti: qisqa vaqtda juda koʻp soʻrov yuborildi. Birozdan keyin urinib koʻring.' : 'Google limiti tugadi. Birozdan keyin yoki ertaga urinib koʻring.', 'LIMIT', wait);
  if (status === 400 || status === 413 || status === 422) return say('Xizmat bu matnni qabul qilmadi. Shu boʻlakni qisqartirib yoki tuzatib koʻring.', 'TEXT');
  return say(`Ovoz xizmati vaqtincha javob bermayapti (${status}).`, 'DOWN', wait);
}
const net = async (url, opts) => { try { return await fetch(url, opts); } catch (e) { if (opts.signal?.aborted && opts.signal.reason?.name !== 'TimeoutError') throw say('Bekor qilindi', 'CANCELLED'); throw e.name === 'TimeoutError' || opts.signal?.aborted ? say('Ovoz xizmati juda sekin javob beryapti.', 'SLOW') : say('Internetga ulanib boʻlmadi.', 'DOWN'); } };

/** Asks the provider whether the key works. Costs nothing. */
export async function checkKey(key) {
  const provider = providerOf(key);
  if (!provider) throw say('Bu OpenRouter yoki Google AI Studio kalitiga oʻxshamaydi.', 'KEY');
  const signal = AbortSignal.timeout(15000);
  const res = provider === 'openrouter' ? await net(`${OR}/key`, { headers: { authorization: `Bearer ${key}` }, signal }) : await net(`${GG}/models?pageSize=1`, { headers: { 'x-goog-api-key': key }, signal });
  if (!res.ok) throw res.status === 400 ? say('API kalit notoʻgʻri yoki oʻchirilgan. Kalitni qaytadan kiriting.', 'KEY') : await refuse(res, provider);
  await res.body?.cancel().catch(() => {});
  return provider;
}

/** AbortSignal.any, also where a phone's web view is too old for it. */
function any(list) {
  if (AbortSignal.any) return AbortSignal.any(list);
  const c = new AbortController(); for (const x of list) { if (x.aborted) c.abort(x.reason); else x.addEventListener('abort', () => c.abort(x.reason), { once: true }); } return c.signal;
}
const fromBase64 = (t) => Uint8Array.from(atob(t), (c) => c.charCodeAt(0));

let mpeg; // MP3 says its own sample rate, raw PCM from this service does not
async function readMp3(bytes) {
  mpeg ??= import('mpg123-decoder').then(async ({ MPEGDecoder }) => { const d = new MPEGDecoder(); await d.ready; return d; });
  const d = await mpeg, r = d.decode(bytes); await d.reset();
  return r.samplesDecoded > r.sampleRate * 0.15 ? { rate: r.sampleRate, samples: r.channelData[0].slice() } : null;
}
async function copyOnce({ key, provider, text, sample, style, speed, signal }) {
  const input_references = [{ type: 'input_audio', input_audio: { data: `data:audio/wav;base64,${sample.audio}` } }]; if (sample.text) input_references.push({ type: 'text', text: sample.text });
  const res = await net(`${OR}/audio/speech`, { method: 'POST', signal, headers: { 'content-type': 'application/json', authorization: `Bearer ${key}` }, body: JSON.stringify({ model: COPY, input: text, response_format: 'mp3', speed, ...(style && { instructions: style }), input_references }) });
  if (!res.ok) return { status: res.status, error: await refuse(res, provider) };
  return { pcm: await readMp3(new Uint8Array(await res.arrayBuffer())) };
}

async function once({ key, provider, model, text, voice, style, signal }) {
  const headers = { 'content-type': 'application/json' };
  if (provider === 'openrouter') {
    const send = (extra) => net(`${OR}/audio/speech`, { method: 'POST', signal, headers: { ...headers, authorization: `Bearer ${key}` }, body: JSON.stringify({ model: `google/${model}`, input: text, voice, response_format: 'pcm', ...extra }) });
    let res = await send({ instructions: style });
    if (res.status === 400) { await res.body?.cancel(); res = await send({}); } // a route without delivery instructions
    if (!res.ok) return { status: res.status, error: await refuse(res, provider) };
    return { pcm: readPcm(new Uint8Array(await res.arrayBuffer()), res.headers.get('content-type') ?? '') };
  }
  const res = await net(`${GG}/models/${model}:generateContent`, { method: 'POST', signal, headers: { ...headers, 'x-goog-api-key': key }, body: JSON.stringify({
    contents: [{ role: 'user', parts: [{ text, speech_metadata: { style } }] }],
    generationConfig: { responseModalities: ['AUDIO'], speechConfig: { voiceConfig: { voice } } } }) });
  if (!res.ok) return { status: res.status, error: await refuse(res, provider) };
  const d = (await res.json()).candidates?.[0]?.content?.parts?.find((p) => p.inlineData?.data)?.inlineData;
  return { pcm: d && readPcm(fromBase64(d.data), d.mimeType) };
}

async function piece(o) {
  let last = say('Ovoz xizmati boʻsh javob qaytardi.', 'EMPTY');
  for (const model of o.sample ? [COPY, COPY] : MODELS) {
    const r = await (o.sample ? copyOnce : once)({ ...o, model, signal: any([o.signal, AbortSignal.timeout(120000)]) });
    if (r.pcm) return r.pcm;
    if (r.error) { last = r.error; if (!['LIMIT', 'DOWN'].includes(last.code) || (o.sample && last.code === 'LIMIT')) throw o.sample && r.status === 400 ? say('Xizmat bu namunani yoki matnni qabul qilmadi. Boshqa namuna yozib koʻring.', 'SAMPLE') : last; }
  }
  throw last;
}

/** parts: [{ text, voice, pause }], samples: { voice: { audio: base64 WAV, text } } for copied voices → [{ rate, samples, pause }] in order, three requests at a time. */
export async function speakCloud({ key, parts, samples = {}, speed = 1, style, copyStyle, signal, onProgress }) {
  const provider = providerOf(key), out = new Array(parts.length), stop = new AbortController(), both = any([signal, stop.signal]);
  let next = 0, done = 0;
  const lane = async () => { while (next < parts.length) { const i = next++; out[i] = { ...(await piece({ key, provider, style: samples[parts[i].voice] ? copyStyle : style, text: parts[i].text, voice: parts[i].voice, sample: samples[parts[i].voice], speed, signal: both })), pause: parts[i].pause }; onProgress?.(++done / parts.length); } };
  try { await Promise.all([lane(), lane(), lane()]); } catch (e) { stop.abort(); throw e; }
  return out;
}
