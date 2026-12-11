// Tayyor ovoz fayllarini ishlatadi: assets/voice/<dialogue_id>.mp3|wav. (Masalan, ElevenLabs'da yaratilgan.)
import fs from 'node:fs';
import { p, duration } from '../../lib.mjs';
export default {
  async synthesize({ id, episode }) {
    for (const ext of ['mp3', 'wav', 'm4a']) {
      const f = p('assets/voice', episode, `${id}.${ext}`);
      if (fs.existsSync(f)) return { file: f, mock: false, provider: 'import', duration: duration(f) };
    }
    throw new Error(`assets/voice/${episode}/${id}.mp3 topilmadi. Faylni qo‘ying yoki VOICE_PROVIDER=elevenlabs (ELEVENLABS_API_KEY) ishlating.`);
  },
};
