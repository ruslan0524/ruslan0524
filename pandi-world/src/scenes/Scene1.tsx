import React from 'react';
import { Pandi3D } from '../characters/Pandi3D';
import { Bamboo, Ground, GrassTufts, Pollen, Butterfly, Sun, SkyDome, Shadow } from './props';
import { Rig } from './Rig';
import { SceneProps, seg, ease, easeOut, lerp, rng } from '../lib/anim';
import { useEp } from '../EpisodeContext';

const trunks = (() => { const r = rng(4); return Array.from({ length: 16 }, (_, i) => ({ x: (r() - 0.5) * 20, z: -2 - r() * 16, h: 8 + r() * 6, s: r() * 6 })); })();
export const Scene1: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const { speaking } = useEp();
  const D = portrait ? 1.55 : 1;
  const wake = ease(seg(t, 1.1, 2.3));                 // yotgan holatdan turish
  const rotZ = 1.32 * (1 - wake);
  const yawn = t > 1.0 && t < 2.2;
  const talk = speaking(T, 'pandi');
  const hopA = (a: number) => (t > a && t < a + 0.55 ? Math.sin(Math.PI * seg(t, a, a + 0.55)) * 0.45 : 0);
  const hop = hopA(3.6) + hopA(5.0) + hopA(6.2);
  const arms = yawn ? 2.7 : 0.3;
  const wave = seg(t, 7.3, 7.8) * (t > 7.2 ? 1 : 0);
  const mouth = yawn ? 'o' : talk ? 'talk' : t > 7.2 ? 'grin' : t < 1.0 ? 'smile' : 'smile';
  const cam = ease(seg(t, 0, 10));
  return (
    <group>
      <color attach="background" args={['#cfe9c4']} />
      <fog attach="fog" args={['#d8efc0', 14, 60]} />
      <SkyDome top="#9fd8ff" mid="#ffe6b0" bottom="#fff4c8" />
      <Sun position={[18, 12, -60]} r={6} />
      <Rig pos={[lerp(1.0, 0.1, cam) + Math.sin(t * 0.7) * 0.1, lerp(1.6, 2.2, cam), lerp(7.0, 8.4, cam) * D]} look={[0, lerp(0.7, 1.35, cam), 0]} roll={Math.sin(t * 0.5) * 0.015} />
      <hemisphereLight args={['#fff2c8', '#6fbf5a', 0.95]} />
      <directionalLight position={[8, 10, 6]} intensity={2.1} color="#fff0cc" />
      <directionalLight position={[-6, 4, 4]} intensity={0.55} color="#9fd4ff" />
      <Ground color="#79c565" />
      <GrassTufts n={70} area={9} />
      {trunks.map((k, i) => <Bamboo key={i} position={[k.x, 0, k.z]} h={k.h} T={T} seed={k.s} />)}
      <Bamboo position={[-1.6, 0, -1.0]} h={11} T={T} seed={1} />
      <Bamboo position={[-2.1, 0, -1.4]} h={9} T={T} seed={2} tone="#76c957" />
      <Pollen T={T} center={[0, 2.5, 1]} spread={[7, 5, 5]} />
      <Butterfly position={[1.6, 1.8, 0.5]} T={T} seed={1} />
      <Butterfly position={[-1.0, 2.4, 1.2]} T={T} seed={3} color="#ff6aa0" />
      <Shadow position={[0, 0, 0.1]} r={1.0} o={0.3 * wake + 0.12} />
      <Pandi3D position={[lerp(1.2, 0, wake), lerp(0.92, 0, wake) + hop, 0]} rotation={[0, 0, rotZ]} eyes={t < 1.15 ? 'closed' : 'open'} mouth={mouth as any} armR={arms} armL={arms}
        wave={wave} brow={t < 1.2 ? 0 : 0.9} tilt={t < 1.1 ? 0.12 : 0} bob={1} seed={1} crouch={0} look={[t > 7 ? 0 : 0.6, 0]} />
    </group>
  );
};
