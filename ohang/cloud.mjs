// Natural voices through Gemini text to speech, with the user's own key: from OpenRouter ("sk-or-…") or from Google AI Studio.
import { speakCopy } from './clone.mjs';
import { any, net, refuse, say } from './http.mjs';
import { readPcm } from './wave.mjs';
const env = globalThis.process?.env ?? {};
const OR = env.OHANG_OPENROUTER_URL || 'https://openrouter.ai/api/v1';
const GG = env.OHANG_GEMINI_URL || 'https://generativelanguage.googleapis.com/v1beta';
const MODELS = ['gemini-3.8-flash-tts', 'gemini-3.8-flash-lite-tts']; // the more expressive one first; the other has its own quota
const NAMES = { openrouter: 'OpenRouter', gemini: 'Google' };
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

/** Asks the provider whether the key works. Costs nothing. */
export async function checkKey(key) {
  const provider = providerOf(key);
  if (/^sk_/.test(key)) throw say('Bu ElevenLabs kalitiga oʻxshaydi. Uni «Ovozim» boʻlimidagi sozlamalarga kiriting.', 'KEY');
  if (!provider) throw say('Bu OpenRouter yoki Google AI Studio kalitiga oʻxshamaydi.', 'KEY');
  const signal = AbortSignal.timeout(15000);
  const res = provider === 'openrouter' ? await net(`${OR}/key`, { headers: { authorization: `Bearer ${key}` }, signal }) : await net(`${GG}/models?pageSize=1`, { headers: { 'x-goog-api-key': key }, signal });
  if (!res.ok) throw res.status === 400 ? say('API kalit notoʻgʻri yoki oʻchirilgan. Kalitni qaytadan kiriting.', 'KEY') : await refuse(res, NAMES[provider]);
  await res.body?.cancel().catch(() => {});
  return provider;
}

const fromBase64 = (t) => Uint8Array.from(atob(t), (c) => c.charCodeAt(0));

async function once({ key, provider, model, text, voice, style, signal }) {
  const headers = { 'content-type': 'application/json' };
  if (provider === 'openrouter') {
    const send = (extra) => net(`${OR}/audio/speech`, { method: 'POST', signal, headers: { ...headers, authorization: `Bearer ${key}` }, body: JSON.stringify({ model: `google/${model}`, input: text, voice, response_format: 'pcm', ...extra }) });
    let res = await send({ instructions: style });
    if (res.status === 400) { await res.body?.cancel(); res = await send({}); } // a route without delivery instructions
    if (!res.ok) return { status: res.status, error: await refuse(res, NAMES[provider]) };
    return { pcm: readPcm(new Uint8Array(await res.arrayBuffer()), res.headers.get('content-type') ?? '') };
  }
  const res = await net(`${GG}/models/${model}:generateContent`, { method: 'POST', signal, headers: { ...headers, 'x-goog-api-key': key }, body: JSON.stringify({
    contents: [{ role: 'user', parts: [{ text, speech_metadata: { style } }] }],
    generationConfig: { responseModalities: ['AUDIO'], speechConfig: { voiceConfig: { voice } } } }) });
  if (!res.ok) return { status: res.status, error: await refuse(res, NAMES[provider]) };
  const d = (await res.json()).candidates?.[0]?.content?.parts?.find((p) => p.inlineData?.data)?.inlineData;
  return { pcm: d && readPcm(fromBase64(d.data), d.mimeType) };
}

const limit = (signal) => any([signal, AbortSignal.timeout(120000)]);
async function piece(o) {
  if (o.sample) return speakCopy({ ...o, limit });
  let last = say('Ovoz xizmati boʻsh javob qaytardi.', 'EMPTY');
  for (const model of MODELS) {
    const r = await once({ ...o, model, signal: limit(o.signal) });
    if (r.pcm) return r.pcm;
    if (r.error) { last = r.error; if (!['LIMIT', 'DOWN'].includes(last.code)) throw last; }
  }
  throw last;
}

/** parts: [{ text, voice, pause }], samples: { voice: { engine, key, audio, text, remote } } for copied voices → [{ rate, samples, pause }] in order, three requests at a time. */
export async function speakCloud({ key, parts, samples = {}, speed = 1, lang, style, copyStyle, signal, onProgress }) {
  const provider = providerOf(key), out = new Array(parts.length), stop = new AbortController(), both = any([signal, stop.signal]);
  let next = 0, done = 0;
  const lane = async () => { while (next < parts.length) { const i = next++; out[i] = { ...(await piece({ key, provider, style: samples[parts[i].voice] ? copyStyle : style, text: parts[i].text, voice: parts[i].voice, sample: samples[parts[i].voice], speed, lang, signal: both })), pause: parts[i].pause }; onProgress?.(++done / parts.length); } };
  try { await Promise.all([lane(), lane(), lane()]); } catch (e) { stop.abort(); throw e; }
  return out;
}
