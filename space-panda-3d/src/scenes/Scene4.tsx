import React from 'react';
import { Stars } from '@react-three/drei';
import * as THREE from 'three';
import { SpacePanda3D } from '../characters/SpacePanda3D';
import { Moon, Earth, Alien, Donut } from './props';
import { Rig } from './Rig';
import { SceneProps, seg, ease, easeBack, easeOut, lerp } from '../lib/anim';
import cues from '../lib/cues.json';

export const Scene4: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const D = portrait ? 1.9 : 1;
  const f = T * 30;
  const popT = cues.alien.pop - 25, hf = cues.alien.highfive - 25, dn = cues.alien.donut - 25;
  const pandaX = portrait ? -1.0 : -1.5, alienX = portrait ? 0.95 : 1.4;
  const rise = easeBack(seg(t, popT, popT + 0.9));
  const aY = -1.4 + 1.4 * rise;
  const jump = Math.sin(Math.PI * seg(t, hf - 0.35, hf + 0.35)) * 0.9;
  const hug = seg(t, hf - 1.2, hf);                                    // do'st tomon yaqinlashish
  const aX = lerp(alienX + 0.6, alienX, ease(seg(t, popT, popT + 1.0)));
  const clap = seg(t, hf - 0.15, hf);
  const burst = seg(t, hf, hf + 0.7);
  const donutIn = easeBack(seg(t, dn, dn + 0.8));
  const sq = 1 + Math.sin(Math.PI * seg(t, popT, popT + 0.5)) * 0.25;
  const mouth = t < popT ? 'smile' : t < hf ? 'o' : 'talk';
  const lookX = t < popT ? 0 : 1;
  return (
    <group>
      <color attach="background" args={['#04050c']} />
      <Rig pos={[Math.sin(t * 0.35) * 2.2, 1.8 + Math.sin(t * 0.4) * 0.2, 8.4 * D]} look={[0.1, 1.2, 0]} roll={Math.sin(t * 0.5) * 0.02} />
      <ambientLight intensity={0.75} />
      <directionalLight position={[-5, 8, 5]} intensity={2.5} color="#fff6e8" />
      <directionalLight position={[6, 2, 4]} intensity={0.7} color="#7aa8ff" />
      <pointLight position={[0.2, 2.1, 1.5]} intensity={donutIn * 30} color="#ff7bc2" distance={9} />
      <Stars radius={100} depth={40} count={3500} factor={6} saturation={0} fade />
      <Earth position={[portrait ? 4 : 9, portrait ? 11 : 7, -26]} r={portrait ? 4 : 3.4} T={T} />
      <Moon />
      {/* alien krateri */}
      <mesh position={[alienX, 0.045, 0.2]} rotation={[-Math.PI / 2, 0, 0]}><circleGeometry args={[0.95, 32]} /><meshBasicMaterial color="#25252e" /></mesh>
      <group position={[alienX, 0, 0.2]}>
        {rise < 0.99 && null}
      </group>
      {t > popT - 0.05 && (
        <Alien position={[aX, aY + jump, 0.2]} rotation={[0, -0.35 - hug * 0.25, 0]} f={f} scale={1.15}
          armL={lerp(0.5, 2.2, clap)} squash={sq} happy={seg(t, hf, hf + 0.3)} />
      )}
      <SpacePanda3D
        position={[pandaX + hug * 0.55, jump * 0.2, 0.2]} rotation={[0, 0.5 + hug * 0.1, 0]} mouth={mouth as any}
        brow={0.8} look={[lookX, 0]} floatAmt={0.5} seed={4} jetpack
        armR={lerp(0.3, 1.45, clap)} armL={0.3} wave={0} legs={jump > 0.05 ? 0.6 : 0}
      />
      {/* high-five uchquni */}
      {burst > 0 && burst < 1 && Array.from({ length: 12 }, (_, j) => {
        const a = (j / 12) * 6.283, r = easeOut(burst) * 1.1;
        return <mesh key={j} position={[0.35 + Math.cos(a) * r, 1.55 + Math.sin(a) * r, 0.8]} scale={0.1 * (1 - burst) + 0.01}><sphereGeometry args={[1, 8, 6]} /><meshBasicMaterial color={j % 2 ? '#ffe14d' : '#ffffff'} /></mesh>;
      })}
      {donutIn > 0.01 && <Donut position={[0.3, 2.35 + Math.sin(t * 2) * 0.1 + (1 - donutIn) * 0.8, 0.9]} scale={donutIn * 1.15} T={T} />}
    </group>
  );
};
