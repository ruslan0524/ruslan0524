// Umumiy "HTTP ishi" adapteri (tashqi image-to-video xizmati uchun shablon). SINAB KO'RILMAGAN.
// Muhit: VIDEO_API_URL (POST -> { id }), VIDEO_API_STATUS_URL (GET ...?id= -> { status: 'done'|'failed'|..., url }), VIDEO_API_KEY.
// Xizmatingiz javob formatiga qarab shu faylni moslang. Kalit bo'lmasa aniq xato beradi (soxta natija yozmaydi).
import fs from 'node:fs';
import path from 'node:path';
export default {
  async generate({ scene, prompt, negative, image, out }) {
    const { VIDEO_API_URL, VIDEO_API_STATUS_URL, VIDEO_API_KEY } = process.env;
    if (!VIDEO_API_URL || !VIDEO_API_KEY) throw new Error('VIDEO_API_URL va VIDEO_API_KEY o‘rnatilmagan. VIDEO_PROVIDER=local3d (lokal 3D render) yoki mock ishlating.');
    const body = { prompt, negative_prompt: negative, duration: scene.duration, aspect_ratio: '9:16', image: image && fs.existsSync(image) ? fs.readFileSync(image).toString('base64') : undefined };
    const r = await fetch(VIDEO_API_URL, { method: 'POST', headers: { Authorization: `Bearer ${VIDEO_API_KEY}`, 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    if (!r.ok) throw new Error(`Video API xatosi ${r.status}: ${(await r.text()).slice(0, 300)}`);
    const { id } = await r.json();
    for (let i = 0; i < 120; i++) {
      await new Promise((ok) => setTimeout(ok, 5000));
      const s = await (await fetch(`${VIDEO_API_STATUS_URL}?id=${id}`, { headers: { Authorization: `Bearer ${VIDEO_API_KEY}` } })).json();
      if (s.status === 'failed') throw new Error('Video generatsiya muvaffaqiyatsiz: ' + JSON.stringify(s).slice(0, 300));
      if (s.status === 'done' && s.url) { fs.mkdirSync(path.dirname(out), { recursive: true }); fs.writeFileSync(out, Buffer.from(await (await fetch(s.url)).arrayBuffer())); return { file: out, mock: false, provider: 'http' }; }
    }
    throw new Error('Video generatsiya vaqti tugadi');
  },
};
