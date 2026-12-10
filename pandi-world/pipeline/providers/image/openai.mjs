// OpenAI Images adapteri (OPENAI_API_KEY kerak). DIQQAT: bu adapter shu muhitda sinab ko'rilmagan (kalit yo'q edi).
// Referens rasm bo'lsa /v1/images/edits (barcha referenslar yuboriladi), bo'lmasa /v1/images/generations.
import fs from 'node:fs';
import path from 'node:path';
import { p } from '../../lib.mjs';
export default {
  async generate({ prompt, negative, references = [], width = 1024, height = 1536, out }) {
    const key = process.env.OPENAI_API_KEY;
    if (!key) throw new Error('OPENAI_API_KEY o‘rnatilmagan (.env ga yozing). Yoki IMAGE_PROVIDER=mock ishlating.');
    const model = process.env.OPENAI_IMAGE_MODEL || 'gpt-image-1';
    const full = `${prompt}\nAVOID: ${negative}`;
    let res;
    if (references.length) {
      const fd = new FormData();
      fd.set('model', model); fd.set('prompt', full); fd.set('size', `${width}x${height}`);
      for (const r of references) fd.append('image[]', new Blob([fs.readFileSync(p(r))]), path.basename(r));
      res = await fetch('https://api.openai.com/v1/images/edits', { method: 'POST', headers: { Authorization: `Bearer ${key}` }, body: fd });
    } else {
      res = await fetch('https://api.openai.com/v1/images/generations', { method: 'POST', headers: { Authorization: `Bearer ${key}`, 'Content-Type': 'application/json' }, body: JSON.stringify({ model, prompt: full, size: `${width}x${height}` }) });
    }
    if (!res.ok) throw new Error(`OpenAI rasm xatosi ${res.status}: ${(await res.text()).slice(0, 300)}`);
    const j = await res.json();
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, Buffer.from(j.data[0].b64_json, 'base64'));
    return { file: out, mock: false, provider: 'openai' };
  },
};
