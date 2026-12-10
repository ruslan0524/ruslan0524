import React, { useEffect, useState } from 'react';
import { AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { FPS, sceneAt, SCENE_STARTS } from './lib/timeline';
import { Scene1 } from './scenes/Scene1';
import { Scene2 } from './scenes/Scene2';
import { Scene3 } from './scenes/Scene3';
import { Scene4 } from './scenes/Scene4';
import { Scene5 } from './scenes/Scene5';
import { Captions, Countdown, Flash, SubscribePill } from './Overlays';

const FONT_CSS = `
@font-face{font-family:Geist;font-weight:600 700;font-display:block;src:url(${staticFile('fonts/geist-latin-ext-600-normal.woff2')}) format("woff2");unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF}
@font-face{font-family:Geist;font-weight:600 700;font-display:block;src:url(${staticFile('fonts/geist-latin-600-normal.woff2')}) format("woff2");unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}`;

export const SpacePanda: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const [handle] = useState(() => delayRender('fonts'));
  const [ready, setReady] = useState(false);
  useEffect(() => {
    Promise.all([document.fonts.load('700 60px Geist', 'Obuna boʻling!'), document.fonts.load('700 60px Geist', 'ʻabc')]).then(() => document.fonts.ready).catch(() => {}).then(() => { setReady(true); continueRender(handle); });
  }, [handle]);
  const T = frame / FPS, portrait = height > width;
  const si = sceneAt(T), t = T - SCENE_STARTS[si];
  const sp = { t, T, portrait };
  return (
    <AbsoluteFill style={{ background: '#05060f' }}>
      <style>{FONT_CSS}</style>
      {ready && (
        <ThreeCanvas width={width} height={height} camera={{ position: [0, 2, 10], fov: 40, near: 0.1, far: 400 }} gl={{ antialias: true }}>
          {si === 0 && <Scene1 {...sp} />}
          {si === 1 && <Scene2 {...sp} />}
          {si === 2 && <Scene3 {...sp} />}
          {si === 3 && <Scene4 {...sp} />}
          {si === 4 && <Scene5 {...sp} />}
        </ThreeCanvas>
      )}
      {ready && <><Countdown T={T} portrait={portrait} W={width} H={height} /><SubscribePill T={T} portrait={portrait} W={width} H={height} /><Captions T={T} portrait={portrait} W={width} H={height} /><Flash T={T} /></>}
    </AbsoluteFill>
  );
};
