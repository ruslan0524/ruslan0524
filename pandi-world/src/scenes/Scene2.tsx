import React from 'react';
import { Pandi3D } from '../characters/Pandi3D';
import { Bamboo, Ground, GrassTufts, Pollen, Sun, SkyDome, Shadow, MapSheet, Sparkles } from './props';
import { Rig } from './Rig';
import { SceneProps, seg, ease, easeOut, easeBack, lerp, rng } from '../lib/anim';
import { useEp } from '../EpisodeContext';

const trunks = (() => { const r = rng(8); return Array.from({ length: 14 }, () => ({ x: (r() - 0.5) * 18, z: -3 - r() * 14, h: 8 + r() * 6, s: r() * 6 })); })();
export const Scene2: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const { speaking } = useEp();
  const D = portrait ? 1.5 : 1;
  const rise = ease(seg(t, 0.5, 2.4));                  // xarita ryukzakdan ko'tariladi
  const front = ease(seg(t, 7.2, 9.6));                 // kameraga yaqinlashadi
  const glow = seg(t, 1.0, 2.0);
  const mix = ease(seg(t, 1.6, 2.6));                   // Parij paydo bo'ladi
  const talk = speaking(T, 'pandi');
  const mp: [number, number, number] = [lerp(-0.85, 0.05, rise) + front * 0.1, lerp(1.3, 3.55, rise) + Math.sin(t * 2.2) * 0.07 * rise, lerp(-0.4, 1.3, rise) + front * 1.5];
  const mapScale = lerp(0.2, 0.75, rise) * (1 + front * 0.4);
  const hop = t > 6.0 && t < 6.6 ? Math.sin(Math.PI * seg(t, 6.0, 6.6)) * 0.4 : 0;
  const cam = ease(seg(t, 6.5, 10));
  return (
    <group>
      <color attach="background" args={['#cfe9c4']} />
      <fog attach="fog" args={['#d8efc0', 14, 60]} />
      <SkyDome top="#8fd0ff" mid="#ffe6b0" bottom="#fff4c8" />
      <Sun position={[-16, 12, -60]} r={6} />
      <Rig pos={[lerp(0.8, 0.1, cam), lerp(2.5, 3.2, cam), lerp(7.6, 6.2, cam) * D]} look={[0, lerp(2.0, 3.1, cam), 0]} roll={Math.sin(t * 0.5) * 0.012} />
      <hemisphereLight args={['#fff2c8', '#6fbf5a', 0.9]} />
      <directionalLight position={[6, 9, 6]} intensity={1.9} color="#fff0cc" />
      <pointLight position={[0, 3, 2.2]} intensity={glow * 14} color="#ffd86a" distance={8} />
      <Ground color="#79c565" />
      <GrassTufts n={60} area={8} seed={5} />
      {trunks.map((k, i) => <Bamboo key={i} position={[k.x, 0, k.z]} h={k.h} T={T} seed={k.s} />)}
      <Bamboo position={[-3.2, 0, -2.0]} h={11} T={T} seed={1} />
      <Pollen T={T} center={[0, 2.5, 1]} spread={[7, 5, 5]} seed={4} />
      <Shadow position={[0, 0, 0.1]} r={1.0} o={0.3} />
      <Pandi3D position={[0, hop, 0]} rotation={[0, 0.75, 0]} flap={seg(t, 0, 0.6) * (1 - 0)} mouth={talk ? 'talk' : t < 2.4 ? 'o' : 'grin'} brow={1}
        armR={t > 0.4 && t < 2.5 ? 1.7 : 0.35} armL={0.35} look={[-0.5, 1]} seed={2} bob={1} wave={t > 8.8 ? 0 : 0} />
      {rise > 0.01 && <MapSheet position={mp} rotation={[0, 0, Math.sin(t * 1.5) * 0.03]} scale={mapScale} kind="old" kind2="paris" mix={mix} glow={glow} T={T} />}
      <Sparkles position={[0.05, 3.1, 1.5]} T={T} t0={T - t + 1.2} n={16} r={1.6} dur={1.8} />
      <Sparkles position={[0.05, 3.1, 1.5]} T={T} t0={T - t + 2.4} n={12} r={1.2} dur={1.6} color="#9fe3ff" />
    </group>
  );
};
