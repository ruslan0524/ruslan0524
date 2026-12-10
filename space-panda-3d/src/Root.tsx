import React from 'react';
import { Composition } from 'remotion';
import { SpacePanda } from './SpacePanda';
import { FPS, TOTAL_FRAMES } from './lib/timeline';

export const Root: React.FC = () => (
  <>
    <Composition id="SpacePanda16x9" component={SpacePanda} durationInFrames={TOTAL_FRAMES} fps={FPS} width={1920} height={1080} />
    <Composition id="SpacePanda9x16" component={SpacePanda} durationInFrames={TOTAL_FRAMES} fps={FPS} width={1080} height={1920} />
  </>
);
