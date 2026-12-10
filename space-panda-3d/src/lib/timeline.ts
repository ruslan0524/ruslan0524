export const FPS = 30;
export const TOTAL_SECONDS = 40;
export const TOTAL_FRAMES = TOTAL_SECONDS * FPS;
/** Sahna chegaralari (soniya): 0-8, 8-16, 16-25, 25-33, 33-40 */
export const SCENE_STARTS = [0, 8, 16, 25, 33, 40];
export const CAPTIONS = [
  '3... 2... 1... Pandoʻsh koinotga uchmoqda! 🚀🐼',
  'Yulduzlar orasida haqiqiy poyga! ✨🪐',
  'Oyda tortishish kuchi yoʻq ekan! Uchib yuribman! 🌕🤸',
  'Koinotda yangi doʻst topdim! 👽🍩',
  'Keyingi safar qaysi sayyoraga uchamiz? Marsgami? 🔴👇',
];
export const sceneAt = (t: number) => {
  let i = 0;
  while (i < 4 && t >= SCENE_STARTS[i + 1]) i++;
  return i;
};
