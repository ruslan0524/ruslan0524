// ElevenLabs REST adapteri (ELEVENLABS_API_KEY kerak). DIQQAT: REST yo'li shu muhitda sinalmagan (kalit yo'q edi);
// ovozlar bu sessiyada ElevenLabs konnektori orqali yaratilgan va `import` adapteri bilan ulangan.
import fs from 'node:fs';
import path from 'node:path';
import { p, duration } from '../../lib.mjs';
export default {
  async synthesize({ id, text, voice, episode }) {
    const key = process.env.ELEVENLABS_API_KEY;
    if (!key) throw new Error('ELEVENLABS_API_KEY o‘rnatilmagan (.env ga yozing).');
    const out = p('assets/voice', episode, `${id}.mp3`);
    if (fs.existsSync(out) && !process.env.FORCE_VOICE) return { file: out, mock: false, provider: 'elevenlabs(cache)', duration: duration(out) };
    const model = process.env.ELEVENLABS_MODEL || 'eleven_v3';
    const r = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${voice.voice_id}?output_format=mp3_44100_128`, {
      method: 'POST', headers: { 'xi-api-key': key, 'Content-Type': 'application/json' }, body: JSON.stringify({ text, model_id: model, language_code: voice.language }),
    });
    if (!r.ok) throw new Error(`ElevenLabs xatosi ${r.status}: ${(await r.text()).slice(0, 300)}`);
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, Buffer.from(await r.arrayBuffer()));
    return { file: out, mock: false, provider: 'elevenlabs', duration: duration(out) };
  },
};
