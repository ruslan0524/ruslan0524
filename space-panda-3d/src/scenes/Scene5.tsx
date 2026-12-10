import React from 'react';
import { Stars } from '@react-three/drei';
import { SpacePanda3D } from '../characters/SpacePanda3D';
import { Moon, Earth, Flag, Rocket, Banner } from './props';
import { Rig } from './Rig';
import { SceneProps, seg, ease, easeBack, lerp } from '../lib/anim';
import cues from '../lib/cues.json';

export const Scene5: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const D = portrait ? 1.8 : 1;
  const f = T * 30;
  const thudT = cues.flag.thud - 33, flyT = cues.flag.flyby - 33;
  const drop = 1 - ease(seg(t, 0.5, thudT));
  const flagY = drop * 6 - Math.sin(Math.PI * seg(t, thudT, thudT + 0.5)) * 0.06;
  const wave = seg(t, thudT + 0.4, thudT + 0.9);
  const px = portrait ? -1.0 : -1.8, fx = portrait ? 1.0 : 1.4;
  const hop = t > thudT && t < thudT + 0.5 ? Math.sin(Math.PI * seg(t, thudT, thudT + 0.5)) * 0.35 : 0;
  // raketa pastdan o'tadi: chapdan o'ngga
  const fr = seg(t, flyT, flyT + 3.5);
  const rx = portrait ? lerp(-9.5, 10.5, fr) : lerp(-13, 14, fr), ry = (portrait ? 5.6 : 3.7) + Math.sin(fr * 3.1) * 0.35;
  const mouth = t < 1.5 ? 'smile' : t < thudT ? 'o' : 'talk';
  return (
    <group>
      <color attach="background" args={['#04050c']} />
      <Rig pos={[Math.sin(t * 0.4) * 1.4, 2.2 + Math.sin(t * 0.5) * 0.2, 10 * D]} look={[0, portrait ? 2.2 : 1.7, 0]} roll={Math.sin(t * 0.5) * 0.02} />
      <ambientLight intensity={0.75} />
      <directionalLight position={[5, 8, 5]} intensity={2.6} color="#fff6e8" />
      <directionalLight position={[-6, 3, 4]} intensity={0.6} color="#7aa8ff" />
      <Stars radius={100} depth={40} count={3500} factor={6} saturation={0} fade />
      <Earth position={[portrait ? -5.5 : -17, portrait ? 8 : 7, -26]} r={portrait ? 3.6 : 3.4} T={T} />
      <Moon />
      <Flag position={[fx, 0, 0]} T={T} y={flagY} />
      <SpacePanda3D
        position={[px, hop, 0.4]} rotation={[0, 0.35, 0]} mouth={mouth as any} brow={0.9}
        look={[t > flyT ? 1 : 0, t > flyT ? 0.5 : 0]} armR={0.3} armL={t > thudT && t < thudT + 0.5 ? 2.2 : 0.3} wave={wave} floatAmt={0.3} seed={5} jetpack
      />
      {fr > 0 && fr < 1 && (
        <group position={[rx, ry, -1]}>
          <Rocket position={[0, 0, 0]} rotation={[0, 0, -Math.PI / 2]} flame={1} f={f} scale={0.8} />
          <Banner position={[-(portrait ? 3.9 : 5.0), 0, 0]} T={T} w={portrait ? 5.2 : 6.4} />
        </group>
      )}
    </group>
  );
};
