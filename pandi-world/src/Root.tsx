import React from 'react';
import { Composition } from 'remotion';
import { Episode } from './Episode';
import { EPISODES } from './registry';

export const Root: React.FC = () => (
  <>
    {Object.entries(EPISODES).map(([id, { data }]) => (
      <Composition key={id} id={data.EP.composition} component={Episode} defaultProps={{ epId: id }} durationInFrames={data.TOTAL_FRAMES} fps={data.FPS} width={data.EP.width} height={data.EP.height} />
    ))}
  </>
);
