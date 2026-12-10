import React from 'react';
import { Stars } from '@react-three/drei';
import { SpacePanda3D } from '../characters/SpacePanda3D';
import { Moon, Earth } from './props';
import { Rig } from './Rig';
import { SceneProps, seg, ease, easeOut } from '../lib/anim';

export const Scene3: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const D = portrait ? 1.75 : 1;
  const P = 3.2, H = 2.6;                               // sekin harakat: sakrash davri va balandligi
  const hop = Math.min(2, Math.floor(t / P));
  const u = (t % P) / P;
  const air = t < P * 3 ? 1 : 0;
  const y = air * H * 4 * u * (1 - u) * (hop === 1 ? 1.15 : 1);
  const px = -2.2 + (hop + u) * 1.1;
  const flip = hop === 1 ? -6.283 * ease(seg(u, 0.12, 0.88)) : 0;
  const spin = hop === 2 ? 6.283 * ease(seg(u, 0.15, 0.85)) : 0;
  const squash = u < 0.07 || u > 0.93 ? 0.85 : 1;
  const mouth = t < 3 ? 'o' : t < 8 ? 'talk' : 'smile';
  const flail = Math.sin(t * 3.1);
  const camX = px * 0.55;
  return (
    <group>
      <color attach="background" args={['#04050c']} />
      <Rig pos={[camX + Math.sin(t * 0.6) * 0.3, 1.4 + y * 0.45 + Math.sin(t * 0.45) * 0.15, 8.5 * D]} look={[px * 0.7, 1.3 + y * 0.75, 0]} roll={Math.sin(t * 0.5) * 0.025} />
      <ambientLight intensity={0.75} />
      <directionalLight position={[6, 8, 5]} intensity={2.6} color="#fff6e8" />
      <directionalLight position={[-6, 3, 4]} intensity={0.6} color="#7aa8ff" />
      <Stars radius={100} depth={40} count={3500} factor={6} saturation={0} fade />
      <Earth position={[portrait ? 4.5 : -14, portrait ? 12 : 7.5, -26]} r={portrait ? 4 : 3.4} T={T} />
      <Moon />
      <group position={[px, 0, 0.4]}>
        <mesh position={[0, 0.02, 0]} rotation={[-Math.PI / 2, 0, 0]} scale={[1 - y * 0.12, 1 - y * 0.12, 1]}><circleGeometry args={[0.95, 24]} /><meshBasicMaterial color="#000" transparent opacity={0.22 / (1 + y * 0.5)} /></mesh>
      </group>
      <group position={[px, y, 0.4]} scale={[1 / Math.sqrt(squash), squash, 1 / Math.sqrt(squash)]}>
        <group position={[0, 1, 0]} rotation={[flip, spin, 0]}><group position={[0, -1, 0]}>
          <SpacePanda3D
            mouth={mouth as any} brow={mouth === 'o' ? 1 : 0.6} jetpack floatAmt={air ? 0.7 : 0.2}
            armR={air ? 2.0 + flail * 0.55 : 0.4} armL={air ? 1.9 - flail * 0.55 : 0.4} legs={air ? 0.8 : 0} seed={3}
            rotation={[0, hop === 0 ? 0.2 : 0, 0]}
          />
        </group></group>
      </group>
      {/* qo'nish changi */}
      {[0, 1].map((k) => {
        const tl = (k + 1) * P, age = t - tl;
        if (age < 0 || age > 1.6) return null;
        return Array.from({ length: 8 }, (_, j) => (
          <mesh key={k + '-' + j} position={[-2.2 + (k + 1.0) * 1.1 + Math.cos(j * 0.8) * age * 1.8, 0.1 + age * 0.3, 0.4 + Math.sin(j * 0.8) * age * 0.9]} scale={0.18 + age * 0.3}>
            <sphereGeometry args={[1, 10, 8]} /><meshBasicMaterial color="#d6d6e2" transparent opacity={(1 - age / 1.6) * 0.7} depthWrite={false} />
          </mesh>
        ));
      })}
    </group>
  );
};
