// Adapter tanlash. Interfeyslar:
//   image.generate({ prompt, negative, references, width, height, out })  -> { file, mock, provider }
//   video.generate({ scene, prompt, image, out, ... })                    -> { file, mock, provider }
//   voice.synthesize({ id, text, voice, out })                            -> { file, mock, provider, duration }
// Tanlash: IMAGE_PROVIDER / VIDEO_PROVIDER / VOICE_PROVIDER muhit o'zgaruvchilari.
const table = {
  image: { mock: './image/mock.mjs', openai: './image/openai.mjs' },
  video: { local3d: './video/local3d.mjs', mock: './video/mock.mjs', http: './video/http.mjs' },
  voice: { import: './voice/import.mjs', elevenlabs: './voice/elevenlabs.mjs', mock: './voice/mock.mjs' },
};
const defaults = { image: 'mock', video: 'local3d', voice: 'import' };
export const getProvider = async (kind) => {
  const name = (process.env[`${kind.toUpperCase()}_PROVIDER`] || defaults[kind]).toLowerCase();
  if (!table[kind][name]) throw new Error(`${kind.toUpperCase()}_PROVIDER='${name}' noma'lum. Mavjud: ${Object.keys(table[kind]).join(', ')}`);
  const mod = await import(table[kind][name]);
  return { name, impl: mod.default };
};
