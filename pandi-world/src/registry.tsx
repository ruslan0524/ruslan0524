import React from 'react';
import ep01 from '../episodes/ep01.json';
import timing01 from '../episodes/ep01.timing.json';
import { makeEpisode, EpisodeData, EpisodeJson } from './lib/episode';
import { Scene1 } from './scenes/Scene1';
import { Scene2 } from './scenes/Scene2';
import { Scene3 } from './scenes/Scene3';
import { Scene4 } from './scenes/Scene4';
import { Scene5 } from './scenes/Scene5';
import type { SceneProps } from './lib/anim';

export type Registered = { data: EpisodeData; scenes: React.FC<SceneProps>[] };
/** YANGI EPIZOD: 1) episodes/epNN.json va epNN.timing.json, 2) sahna komponentlari, 3) shu yerga bitta qator. */
export const EPISODES: Record<string, Registered> = {
  ep01: { data: makeEpisode(ep01 as unknown as EpisodeJson, timing01 as unknown as Record<string, unknown>), scenes: [Scene1, Scene2, Scene3, Scene4, Scene5] },
};
