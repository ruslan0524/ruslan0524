// Har bir sahna uchun IZCHIL prompt yig'uvchi. Pandi tavsifi, qizil ryukzak va uslub HAR DOIM kiritiladi.
import { loadEpisode, loadCharacters } from './lib.mjs';

const charBlock = (c) => {
  const d = c.locked_design;
  return [`${c.name} — ${c.species}.`, ...Object.entries(d).filter(([k]) => k !== 'never_change').map(([k, v]) => `${k}: ${v}`), `NEVER CHANGE: ${d.never_change.join('; ')}.`].join(' ');
};
export const buildPrompts = (id) => {
  const ep = loadEpisode(id); const chars = loadCharacters(ep);
  const style = chars.pandi.style_bible;
  return ep.scenes.map((sc) => {
    const present = ep.characters.filter((c) => c === 'pandi' || sc.id === 4 && c === 'fox' || sc.id === 5 && c === 'fox');
    const lines = ep.dialogue.filter((d) => d.scene === sc.id).map((d) => `${chars[d.speaker].name} (Uzbek): "${d.text}"`);
    const common = [
      `STYLE: ${style.look}.`,
      `CHARACTER (identical in every shot): ${present.map((c) => charBlock(chars[c])).join(' ')}`,
      `ENVIRONMENT: ${sc.environment}. LOCATION: ${sc.location}.`,
      `CAMERA: ${sc.camera}. FORMAT: vertical 9:16, 1080x1920.`,
      `LIGHTING: ${sc.lighting}.`,
      `EXPRESSION: ${sc.expression}.`,
      `ACTION: ${sc.action}.`,
    ];
    return {
      scene: sc.id, name: sc.name, start: sc.start, end: sc.end, duration: sc.end - sc.start,
      image_prompt: common.join('\n'),
      video_prompt: [...common, lines.length ? `DIALOGUE (lip-sync mouth shapes): ${lines.join(' | ')}` : '', `Keep Pandi's design, proportions, fur pattern and RED backpack exactly the same as the reference image.`].filter(Boolean).join('\n'),
      negative_prompt: style.negative.join(', '),
      references: chars.pandi.reference_images,
    };
  });
};
