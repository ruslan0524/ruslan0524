import React from 'react';
import ep00 from '../episodes/ep00.json';
import timing00 from '../episodes/ep00.timing.json';
import ep01 from '../episodes/ep01.json';
import timing01 from '../episodes/ep01.timing.json';
import { makeEpisode, EpisodeData, EpisodeJson } from './lib/episode';
import { Scene1 } from './scenes/Scene1';
import { Scene2 } from './scenes/Scene2';
import { Scene3 } from './scenes/Scene3';
import { Scene4 } from './scenes/Scene4';
import { Scene5 } from './scenes/Scene5';
import { E1S1, E1S2, E1S3, E1S4, E1S5 } from './scenes/ep01/Scenes';
import type { SceneProps } from './lib/anim';

export type Registered = { data: EpisodeData; scenes: React.FC<SceneProps>[] };
const mk = (j: unknown, t: unknown) => makeEpisode(j as unknown as EpisodeJson, t as unknown as Record<string, unknown>);
/** YANGI EPIZOD: 1) episodes/epNN.json va epNN.timing.json, 2) sahna komponentlari (yoki scenes/Generic.tsx), 3) shu yerga bitta qator. */
export const EPISODES: Record<string, Registered> = {
  ep00: { data: mk(ep00, timing00), scenes: [Scene1, Scene2, Scene3, Scene4, Scene5] },
  ep01: { data: mk(ep01, timing01), scenes: [E1S1, E1S2, E1S3, E1S4, E1S5] },
};
