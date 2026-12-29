// Natural voices through Gemini text to speech, with the user's own key: from OpenRouter ("sk-or-…") or from Google AI Studio.
const OR = process.env.OHANG_OPENROUTER_URL || 'https://openrouter.ai/api/v1';
const GG = process.env.OHANG_GEMINI_URL || 'https://generativelanguage.googleapis.com/v1beta';
const MODELS = ['gemini-3.8-flash-tts', 'gemini-3.8-flash-lite-tts']; // the more expressive one first; the other has its own quota
export const CLOUD_VOICES = [['Sulafat', 'ayol'], ['Kore', 'ayol'], ['Achernar', 'ayol'], ['Zephyr', 'ayol'], ['Leda', 'ayol'], ['Aoede', 'ayol'], ['Charon', 'erkak'], ['Puck', 'erkak'], ['Orus', 'erkak'], ['Algieba', 'erkak'], ['Iapetus', 'erkak'], ['Achird', 'erkak']].map(([id, gender]) => ({ id, name: id, gender }));
export const STYLES = {
  suhbat: 'relaxed and conversational, like talking to a friend across the table, with natural pauses and a light smile',
  ustoz: 'like a kind and patient teacher speaking to one student, clearly articulated, with natural pauses',
  hikoya: 'like a warm storyteller, expressive, letting the important moments breathe',
  yangilik: 'like a calm radio presenter, clear and confident',
};
const LANG = { uz: 'native Uzbek pronunciation as spoken in Tashkent, no Turkish or Russian accent', de: 'native standard German pronunciation', en: 'native English pronunciation', ru: 'native Russian pronunciation', tr: 'native Turkish pronunciation' };
const pace = (s) => (s < 0.8 ? 'very slow, for beginners' : s < 0.95 ? 'slow and unhurried' : s <= 1.1 ? 'calm, natural speed, never rushed' : 'lively and a little faster');
export const styleOf = ({ style, lang, speed }) => `${STYLES[style]}; ${LANG[lang] ?? 'native pronunciation'}; pace: ${pace(speed)}`;
export const providerOf = (key) => (/^sk-or-[\w-]{20,}$/.test(key) ? 'openrouter' : /^[\w.-]{30,200}$/.test(key) && !key.startsWith('sk-') ? 'gemini' : null);

const say = (m, code) => Object.assign(new Error(m), { code });
function refuse(status, provider) {
  if (status === 401 || status === 403) return say('Kalit qabul qilinmadi. Uni tekshirib, qayta kiriting.', 'KEY');
  if (status === 402) return say('OpenRouter hisobida mablagʻ tugagan. Hisobni toʻldiring.', 'MONEY');
  if (status === 429) return say(provider === 'gemini' ? 'Google limiti tugadi. Birozdan keyin yoki ertaga urinib koʻring.' : 'OpenRouter hozir band. Birozdan keyin urinib koʻring.', 'LIMIT');
  return say(`Ovoz xizmati javob bermadi (${status}).`, 'DOWN');
}
const net = async (url, opts) => { try { return await fetch(url, opts); } catch (e) { if (opts.signal?.aborted && opts.signal.reason?.name !== 'TimeoutError') throw say('Bekor qilindi', 'CANCELLED'); throw say(e.name === 'TimeoutError' ? 'Ovoz xizmati juda sekin javob beryapti.' : 'Internetga ulanib boʻlmadi.', 'DOWN'); } };

/** Asks the provider whether the key works. Costs nothing. */
export async function checkKey(key) {
  const provider = providerOf(key);
  if (!provider) throw say('Bu OpenRouter yoki Google AI Studio kalitiga oʻxshamaydi.', 'KEY');
  const signal = AbortSignal.timeout(15000);
  const res = provider === 'openrouter' ? await net(`${OR}/key`, { headers: { authorization: `Bearer ${key}` }, signal }) : await net(`${GG}/models?pageSize=1`, { headers: { 'x-goog-api-key': key }, signal });
  await res.body?.cancel().catch(() => {});
  if (res.status === 400) throw refuse(401);
  if (!res.ok) throw refuse(res.status, provider);
  return provider;
}

/** 16-bit mono PCM from a WAV file or from headerless "audio/pcm;rate=24000". */
export function readPcm(b, mime = '') {
  let rate = Number(/rate=(\d+)/i.exec(mime)?.[1] ?? 24000), from = 0, to = b.length;
  if (b.toString('latin1', 0, 4) === 'RIFF') {
    for (let at = 12; at + 8 <= b.length;) {
      const id = b.toString('latin1', at, at + 4), size = b.readUInt32LE(at + 4), start = at + 8;
      if (id === 'fmt ') { rate = b.readUInt32LE(start + 4); if (b.readUInt16LE(start + 2) !== 1 || b.readUInt16LE(start + 14) !== 16) return null; }
      if (id === 'data') { from = start; to = size && start + size <= b.length ? start + size : b.length; break; }
      at = start + size + (size % 2);
    }
    if (!from) return null;
  }
  const samples = new Float32Array(Math.floor((to - from) / 2));
  for (let i = 0; i < samples.length; i++) samples[i] = b.readInt16LE(from + i * 2) / 32768;
  return samples.length > rate * 0.15 ? { rate, samples } : null;
}

async function once({ key, provider, model, text, voice, style, signal }) {
  const headers = { 'content-type': 'application/json' };
  if (provider === 'openrouter') {
    const send = (extra) => net(`${OR}/audio/speech`, { method: 'POST', signal, headers: { ...headers, authorization: `Bearer ${key}` }, body: JSON.stringify({ model: `google/${model}`, input: text, voice, response_format: 'pcm', ...extra }) });
    let res = await send({ instructions: style });
    if (res.status === 400) { await res.body?.cancel(); res = await send({}); } // a route without delivery instructions
    if (!res.ok) { await res.body?.cancel(); return { status: res.status }; }
    return { pcm: readPcm(Buffer.from(await res.arrayBuffer()), res.headers.get('content-type') ?? '') };
  }
  const res = await net(`${GG}/models/${model}:generateContent`, { method: 'POST', signal, headers: { ...headers, 'x-goog-api-key': key }, body: JSON.stringify({
    contents: [{ role: 'user', parts: [{ text, speech_metadata: { style } }] }],
    generationConfig: { responseModalities: ['AUDIO'], speechConfig: { voiceConfig: { voice } } } }) });
  if (!res.ok) { const t = await res.text(); return { status: /API_KEY_INVALID/.test(t) ? 401 : res.status }; }
  const d = (await res.json()).candidates?.[0]?.content?.parts?.find((p) => p.inlineData?.data)?.inlineData;
  return { pcm: d && readPcm(Buffer.from(d.data, 'base64'), d.mimeType) };
}

async function piece(o) {
  let last = say('Ovoz xizmati boʻsh javob qaytardi.', 'DOWN');
  for (const model of MODELS) {
    const r = await once({ ...o, model, signal: AbortSignal.any([o.signal, AbortSignal.timeout(120000)]) });
    if (r.pcm) return r.pcm;
    if (r.status) { last = refuse(r.status, o.provider); if (r.status < 500 && r.status !== 429 && r.status !== 404) throw last; }
  }
  throw last;
}

/** parts: [{ text, voice, pause }] → [{ rate, samples, pause }] in order, three requests at a time. */
export async function speakCloud({ key, parts, style, signal, onProgress }) {
  const provider = providerOf(key), out = new Array(parts.length), stop = new AbortController(), both = AbortSignal.any([signal, stop.signal]);
  let next = 0, done = 0;
  const lane = async () => { while (next < parts.length) { const i = next++; out[i] = { ...(await piece({ key, provider, style, text: parts[i].text, voice: parts[i].voice, signal: both })), pause: parts[i].pause }; onProgress?.(++done / parts.length); } };
  try { await Promise.all([lane(), lane(), lane()]); } catch (e) { stop.abort(); throw e; }
  return out;
}
