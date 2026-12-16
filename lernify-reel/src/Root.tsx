import React from 'react';
import { Composition } from 'remotion';
import { Lernify } from './Lernify';
import { DURATION, FPS, H, W } from './timeline';
export const Root: React.FC = () => <Composition id="LernifyReel" component={Lernify} durationInFrames={DURATION * FPS} fps={FPS} width={W} height={H} />;
