import React, { createContext, useContext } from 'react';
import type { EpisodeData } from './lib/episode';
export const EpCtx = createContext<EpisodeData | null>(null);
export const useEp = (): EpisodeData => { const v = useContext(EpCtx); if (!v) throw new Error('EpCtx yo‘q'); return v; };
