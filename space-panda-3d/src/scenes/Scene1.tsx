import React from 'react';
import { Stars } from '@react-three/drei';
import { SpacePanda3D } from '../characters/SpacePanda3D';
import { Rocket, Smoke } from './props';
import { Rig } from './Rig';
import { Toon } from '../lib/mat';
import { SceneProps, seg, ease, lerp, mix3, hex } from '../lib/anim';
import cues from '../lib/cues.json';

export const Scene1: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const D = portrait ? 1.95 : 1;
  const ign = cues.launch.ignite, tL = cues.launch.liftoff;
  const up = Math.max(0, t - tL);
  const rY = 0.5 * 1.7 * up * up;
  const pUp = Math.max(0, t - tL - 0.3);
  const pY = 0.5 * 2.0 * pUp * pUp;
  const rx = portrait ? 1.05 : 1.95, px0 = portrait ? -1.0 : -1.95;
  const px = lerp(px0, rx - 1.7, ease(seg(t, tL + 0.3, tL + 2.8)));
  const alt = Math.min(rY, 14);
  const bg = hex(mix3([22, 32, 84], [5, 6, 15], seg(alt, 1, 12)));
  const amp = seg(t, ign, tL + 0.4) * (1 - seg(t, tL + 3, tL + 4.5)) * 0.08;
  const wave = t > 0.4 && t < 3.5 ? seg(t, 0.4, 0.9) * (1 - seg(t, 3.2, 3.5)) : 0;
  const mouth = t > 2.7 && t < 4.6 ? 'talk' : t >= 3.6 && t <= 4.0 ? 'o' : 'smile';
  const f = T * 30;
  const flameP = seg(t, ign, tL + 0.3) * (t > tL ? 1 : 0.35);
  return (
    <group>
      <color attach="background" args={[bg]} />
      <Rig
        pos={[Math.sin(t * 47) * amp, 2.4 + Math.max(rY, pY) * 0.62 + Math.cos(t * 39) * amp, 10 * D]}
        look={[portrait ? 0 : 0, 2 + Math.max(rY, pY) * 0.85, 0]}
      />
      <ambientLight intensity={1.1} />
      <directionalLight position={[4, 8, 6]} intensity={2.3} color="#fff4e0" />
      <pointLight position={[rx, 0.6 + rY * 0.2, 1.5]} intensity={flameP * 40} color="#ff9a3a" distance={14} />
      <Stars radius={90} depth={40} count={2500} factor={5} saturation={0} fade />
      {/* yer */}
      <mesh rotation={[-Math.PI / 2, 0, 0]}><circleGeometry args={[70, 48]} /><Toon color="#2f6a45" /></mesh>
      <mesh position={[rx, 0.15, 0]}><cylinderGeometry args={[2.4, 2.6, 0.3, 36]} /><Toon color="#7b8294" /></mesh>
      {/* minora */}
      <group position={[rx + 1.5, 0, -0.4]}>
        <mesh position={[0, 2.2, 0]}><boxGeometry args={[0.28, 4.4, 0.28]} /><Toon color="#ff4057" /></mesh>
        <mesh position={[-0.55, 2.8, 0]}><boxGeometry args={[1.1, 0.14, 0.14]} /><Toon color="#e8ebf2" /></mesh>
      </group>
      {[[-5, -3], [4.5, -5], [-3.2, -7], [7, -2]].map(([x, z], i) => (
        <group key={i} position={[x, 0, z]}><mesh position={[0, 0.9, 0]}><coneGeometry args={[0.7, 1.8, 10]} /><Toon color="#1f7a4d" /></mesh><mesh position={[0, 0.15, 0]}><cylinderGeometry args={[0.1, 0.12, 0.3]} /><Toon color="#7a4a2a" /></mesh></group>
      ))}
      <Rocket position={[rx, 1.75 + rY, 0]} flame={flameP} f={f} />
      <Smoke t={t} start={ign - 0.2} x={rx} n={36} dur={3.2} />
      <SpacePanda3D
        position={[px, pY, 0.6]} rotation={[0, t > tL + 0.3 ? 0.35 : 0.1, 0]}
        wave={wave} armR={0.25} armL={0.3} mouth={mouth as any} brow={mouth === 'o' ? 1 : 0.4}
        flame={seg(t, ign + 0.1, tL + 0.4)} floatAmt={t > tL + 0.3 ? 1 : 0} seed={1}
      />
    </group>
  );
};
