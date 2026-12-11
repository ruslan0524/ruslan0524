import React, { useEffect, useState } from 'react';
import { AbsoluteFill, continueRender, delayRender, useCurrentFrame, useVideoConfig } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { GEIST_LATIN, GEIST_LATIN_EXT } from './lib/fontData';
import { EPISODES } from './registry';
import { EpCtx } from './EpisodeContext';
import { Badges, Captions, EndCard, Flash, TitleCard, Zzz } from './Overlays';

const FONT_CSS = `
@font-face{font-family:Geist;font-weight:600 700;font-display:block;src:url(${GEIST_LATIN_EXT}) format("woff2");unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF}
@font-face{font-family:Geist;font-weight:600 700;font-display:block;src:url(${GEIST_LATIN}) format("woff2");unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}`;

export const Episode: React.FC<{ epId: string }> = ({ epId }) => {
  const reg = EPISODES[epId];
  const { FPS, sceneAt, STARTS } = reg.data;
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const [handle] = useState(() => delayRender('fonts'));
  const [ready, setReady] = useState(false);
  useEffect(() => {
    Promise.all([document.fonts.load('700 60px Geist', 'Davomi bor... Eyfel ‘ ʻ'), document.fonts.load('700 60px Geist', 'ʻabc o‘rmoni')]).then(() => document.fonts.ready).catch(() => {}).then(() => { setReady(true); continueRender(handle); });
  }, [handle]);
  const T = frame / FPS, portrait = height > width;
  const si = sceneAt(T), t = T - STARTS[si];
  const sp = { t, T, portrait };
  return (
    <AbsoluteFill style={{ background: '#101020' }}>
      <style>{FONT_CSS}</style>
      {ready && (
        <ThreeCanvas width={width} height={height} camera={{ position: [0, 2, 10], fov: 40, near: 0.1, far: 400 }} gl={{ antialias: true }}>
          <EpCtx.Provider value={reg.data}>{React.createElement(reg.scenes[si], sp)}</EpCtx.Provider>
        </ThreeCanvas>
      )}
      {ready && <EpCtx.Provider value={reg.data}><TitleCard T={T} portrait={portrait} H={height} /><Zzz T={T} portrait={portrait} H={height} /><Badges T={T} portrait={portrait} H={height} /><Captions T={T} portrait={portrait} W={width} H={height} /><EndCard T={T} portrait={portrait} W={width} H={height} /><Flash T={T} /></EpCtx.Provider>}
    </AbsoluteFill>
  );
};
