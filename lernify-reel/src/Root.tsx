import React from 'react';
import { Composition } from 'remotion';
import { Lernify } from './Lernify';
import { Cinema } from './Cinema';
import { DURATION, FPS, H, W } from './timeline';
export const Root: React.FC = () => (
  <>
    <Composition id="LernifyReel" component={Lernify} durationInFrames={DURATION * FPS} fps={FPS} width={W} height={H} />
    <Composition id="LernifyCinema" component={Cinema} durationInFrames={DURATION * FPS} fps={FPS} width={W} height={H} defaultProps={{ blur: 0 }} />
  </>
);
