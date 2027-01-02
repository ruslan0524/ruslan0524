// Talking to the voice services: one place for requests, their errors in the user's words, and MP3 decoding.
export const say = (m, code, wait) => Object.assign(new Error(m), { code, wait });

let send = (url, opts) => fetch(url, opts);
/** The phone app puts its own sender here, for services that do not answer web pages directly. */
export const setSender = (f) => { send = f; };
export const net = async (url, opts) => { try { return await send(url, opts); } catch (e) { if (opts.signal?.aborted && opts.signal.reason?.name !== 'TimeoutError') throw say('Bekor qilindi', 'CANCELLED'); throw e.name === 'TimeoutError' || opts.signal?.aborted ? say('Ovoz xizmati juda sekin javob beryapti.', 'SLOW') : say('Internetga ulanib boʻlmadi.', 'DOWN'); } };

/** AbortSignal.any, also where a phone's web view is too old for it. */
export function any(list) {
  if (AbortSignal.any) return AbortSignal.any(list);
  const c = new AbortController(); for (const x of list) { if (x.aborted) c.abort(x.reason); else x.addEventListener('abort', () => c.abort(x.reason), { once: true }); } return c.signal;
}

const MONEY = { OpenRouter: 'openrouter.ai/settings/credits sahifasida toʻldiring.', ElevenLabs: 'elevenlabs.io saytida tarifni yoki kreditni koʻring.', 'Fish Audio': 'fish.audio saytida balansni toʻldiring.' };
/** What went wrong. code: KEY, MONEY, CAP and PLAN need the user; LIMIT and DOWN pass by themselves, `wait` is how many seconds the service asked for. */
export async function refuse(res, name) {
  const { status } = res, t = (await res.text().catch(() => '')).slice(0, 2000), after = Number(res.headers.get('retry-after')), wait = after > 0 ? Math.min(60, after) : undefined;
  if (status === 402 || /quota_exceeded|insufficient[_ ](credit|balance)/i.test(t)) return say(`${name} hisobida mablagʻ yetmadi. ${MONEY[name] ?? ''}`.trim(), 'MONEY');
  if (/can_not_use_instant_voice_cloning|paid_plan_required/.test(t)) return say(`${name} tarifingizda ovozdan nusxa olish yoʻq. Pullik tarif kerak.`, 'PLAN');
  if (/voice_limit_reached|voice_add_edit_limit/.test(t)) return say(`${name} hisobida ovozlar soni chegaraga yetdi. Keraksiz ovozni oʻchiring.`, 'PLAN');
  if (/missing_permissions/.test(t)) return say(`Bu ${name} kalitida ruxsat yetishmaydi: «Text to Speech» va «Voices» ga ruxsat bering.`, 'KEY');
  if (status === 401 || /API_KEY_INVALID|invalid_api_key/.test(t)) return say('API kalit notoʻgʻri yoki oʻchirilgan. Kalitni qaytadan kiriting.', 'KEY');
  if (status === 403) return /limit/i.test(t) ? say(`Shu kalit uchun belgilangan xarajat chegarasi tugadi. ${name} sozlamalarida chegarani oshiring.`, 'CAP') : say('Xizmat soʻrovni rad etdi: kalitda ruxsat yoʻq yoki matn qoidalarga toʻgʻri kelmadi.', 'KEY');
  if (status === 429) return say(name === 'Google' ? 'Google limiti tugadi. Birozdan keyin yoki ertaga urinib koʻring.' : `${name} limiti: qisqa vaqtda juda koʻp soʻrov yuborildi. Birozdan keyin urinib koʻring.`, 'LIMIT', wait);
  if (status === 404) return say(`Soʻralgan ovoz yoki model ${name} da topilmadi.`, 'DOWN');
  if (status === 400 || status === 413 || status === 422) return say('Xizmat bu matnni qabul qilmadi. Shu boʻlakni qisqartirib yoki tuzatib koʻring.', 'TEXT');
  return say(`Ovoz xizmati vaqtincha javob bermayapti (${status}).`, 'DOWN', wait);
}

let mpeg; // MP3 says its own sample rate, raw PCM does not
export async function readMp3(bytes) {
  mpeg ??= import('mpg123-decoder').then(async ({ MPEGDecoder }) => { const d = new MPEGDecoder(); await d.ready; return d; });
  const d = await mpeg, r = d.decode(bytes); await d.reset();
  return r.samplesDecoded > r.sampleRate * 0.15 ? { rate: r.sampleRate, samples: r.channelData[0].slice() } : null;
}
