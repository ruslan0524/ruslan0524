export type EpisodeJson = {
  id: string; composition: string; fps: number; duration: number; width: number; height: number;
  scenes: { id: number; start: number; end: number }[];
  dialogue: { id: string; scene: number; speaker: string; start: number; text: string }[];
  endCard: { text: string; sub?: string; start: number };
  title: string; titleCard?: { title: string; sub: string }; zzz?: boolean; highlight?: string[];
  badges?: { text: string; sub?: string; start: number; end: number; y?: number }[];
};
export type Line = { id: string; speaker: string; text: string; start: number; end: number; scene: number };
/** Epizod JSON + ovoz davomiyliklaridan vaqt jadvali va yordamchi funksiyalar yasaydi. */
export const makeEpisode = (EP: EpisodeJson, timing: Record<string, unknown>) => {
  const FPS = EP.fps;
  const TOTAL_FRAMES = Math.round(EP.duration * FPS);
  const STARTS = [...EP.scenes.map((s) => s.start), EP.duration];
  const LINES: Line[] = EP.dialogue.map((d) => ({ id: d.id, speaker: d.speaker, text: d.text, start: d.start, scene: d.scene, end: d.start + ((timing[d.id] as number) ?? 3) }));
  const sceneAt = (T: number) => { let i = 0; while (i < EP.scenes.length - 1 && T >= STARTS[i + 1]) i++; return i; };
  const speaking = (T: number, who: string) => LINES.some((l) => l.speaker === who && T >= l.start && T <= l.end);
  return { EP, FPS, TOTAL_FRAMES, STARTS, LINES, sceneAt, speaking };
};
export type EpisodeData = ReturnType<typeof makeEpisode>;
