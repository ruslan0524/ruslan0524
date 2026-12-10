import React from 'react';
import { Pandi3D } from '../characters/Pandi3D';
import { Balloon, Cloud, Mountain, SkyDome, Sun, Ground, Bamboo, Sparkles } from './props';
import { Rig } from './Rig';
import { SceneProps, seg, ease, lerp, rng } from '../lib/anim';
import { useEp } from '../EpisodeContext';

const clouds = (() => { const r = rng(12); return Array.from({ length: 16 }, () => ({ x: (r() - 0.5) * 34, y: -4 + r() * 46, z: -6 - r() * 20, s: 1.0 + r() * 1.8, v: 0.3 + r() * 0.5 })); })();
const peaks = (() => { const r = rng(21); return Array.from({ length: 12 }, (_, i) => ({ x: (i - 6) * 7 + (r() - 0.5) * 3, z: -14 - r() * 18, h: 12 + r() * 12, w: 5 + r() * 3 })); })();
export const Scene3: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const { speaking } = useEp();
  const alt = t * 2.3;                                    // ko'tarilish balandligi
  const D = portrait ? 1.45 : 1;
  const talk = speaking(T, 'pandi');
  const orbit = lerp(-0.45, 0.6, ease(seg(t, 0, 15)));
  const cd = 10.5 * D;
  const burner = (t > 0.8 && t < 2.2) || (t > 9.2 && t < 10.4) ? 1 : 0;
  const lookDown = t < 3.4;
  const wave = t > 1.0 && t < 6.5 ? 1 : 0;
  return (
    <group>
      <color attach="background" args={['#8fd0ff']} />
      <SkyDome top="#3f8fe6" mid="#8fd0ff" bottom="#e6f6ff" />
      <Sun position={[30, 26, -80]} r={7} />
      <Rig pos={[Math.sin(orbit) * cd, 1.8 + Math.sin(t * 0.5) * 0.2, Math.cos(orbit) * cd]} look={[0, 1.2, 0]} roll={Math.sin(t * 0.4) * 0.02} />
      <hemisphereLight args={['#e8f4ff', '#a5c8ff', 1.0]} />
      <directionalLight position={[8, 12, 6]} intensity={2.0} color="#fff3d6" />
      {/* pastdagi dunyo: o'rmon, so'ng tog'lar */}
      <group position={[0, -alt, 0]}>
        <Ground color="#79c565" r={60} y={-8} />
        {[-3, 0, 3, -6, 6].map((x, i) => <Bamboo key={i} position={[x * 1.3, -8, -3 - (i % 3)]} h={7} T={T} seed={i} />)}
      </group>
      <group position={[0, -34 - alt * 0.35, 0]}>{peaks.map((p, i) => <Mountain key={i} position={[p.x, 0, p.z]} h={p.h} w={p.w} color={i % 2 ? '#7d8fb3' : '#6e86a8'} />)}</group>
      {clouds.map((c, i) => <Cloud key={i} position={[((c.x - t * c.v + 17) % 34) - 17, ((c.y - alt * 0.8 * c.v) % 46) - 8, c.z]} s={c.s} />)}
      <Cloud position={[-5, 1.3 - ((t * 0.5) % 6) + 3, -3]} s={0.9} o={0.7} />
      <group scale={0.86} position={[0, Math.sin(t * 0.9) * 0.18, 0]} rotation={[Math.sin(t * 0.7) * 0.03, 0, Math.sin(t * 0.8) * 0.03]}>
        <Balloon position={[0, 0, 0]} T={T} burner={burner} />
        <Pandi3D position={[0, -0.42, 0]} scale={0.74} rotation={[0, lookDown ? 0.6 : 0, 0]} mouth={talk ? 'talk' : 'grin'} wave={wave} armL={0.9} brow={0.9}
          look={lookDown ? [0.2, -1] : [0, 0]} seed={3} bob={1} />
      </group>
      <Sparkles position={[0, 3, 1]} T={T} t0={T - t + 14.4} n={10} r={1.4} />
    </group>
  );
};
