import React from 'react';
import { Eiffel, Building, Tree, Lamp, Cafe, Plaza, FlowerPot, SkyDome, Sun, Cloud } from './props';

export const ParisSet: React.FC<{ dusk?: number }> = ({ dusk = 0 }) => (
  <group>
    <SkyDome top={dusk ? '#3d4a9a' : '#5a9cf0'} mid={dusk ? '#e98aa8' : '#ffc9a0'} bottom={dusk ? '#ffd08a' : '#fff0c8'} />
    <Sun position={[-30, dusk ? 6 : 10, -90]} r={7} color={dusk ? '#ffb070' : '#fff2b8'} />
    <Cloud position={[18, 22, -60]} s={3} o={0.6} /><Cloud position={[-24, 28, -70]} s={3.5} o={0.55} />
    <Plaza r={13} />
    <Eiffel position={[0.5, 0, -38]} s={1.0} />
    {[[-9.5, -9, 0.2], [-9.8, -3.5, 0.1], [-12, -15, 0.25], [9.5, -9, -0.2], [9.8, -3.2, -0.1], [12.5, -15, -0.25]].map(([x, z, ry], i) => (
      <Building key={i} position={[x, 0, z]} ry={ry} w={4 + (i % 2)} h={5 + (i % 3) * 1.4} d={4} color={['#f1e3c4', '#efd9b6', '#f6ead2'][i % 3]} roof={['#4a5568', '#5b4a6b', '#45566b'][i % 3]} />
    ))}
    {[[-7, -6], [7, -6], [-6, -12], [6.5, -12.5], [-11, -1], [11.5, -1.5]].map(([x, z], i) => <Tree key={i} position={[x, 0, z]} s={1.1 + (i % 3) * 0.2} color={['#6bb85a', '#7cc46a', '#5aa84c'][i % 3]} />)}
    <Lamp position={[-4.6, 0, -4]} on={dusk} /><Lamp position={[4.6, 0, -4]} on={dusk} />
    <Cafe position={[-5.8, 0, -2]} /><Cafe position={[6, 0, -2.4]} />
    <FlowerPot position={[-3.2, 0, -5.5]} /><FlowerPot position={[3.4, 0, -5.4]} color="#ff9a3c" /><FlowerPot position={[-2.2, 0, -5.8]} color="#ffffff" />
  </group>
);
