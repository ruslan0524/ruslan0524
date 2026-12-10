import React from 'react';
import * as THREE from 'three';
import { useCurrentFrame, spring, useVideoConfig } from 'remotion';
import { Blob, Caps, Toon, OUT } from '../lib/mat';
import type { V3 } from '../lib/anim';

export type Mouth = 'smile' | 'o' | 'talk';
export type PandaProps = {
  position?: V3; rotation?: V3; scale?: number;
  mouth?: Mouth; wave?: number; armR?: number; armL?: number; flame?: number;
  helmet?: boolean; jetpack?: boolean; brow?: number; look?: [number, number];
  floatAmt?: number; seed?: number; legs?: number; popAt?: number;
};
const WHITE = '#fbfbfd', BLACK = '#26212e';

/** Qayta ishlatiladigan 3D panda: poydevor (oyoq) y=-1 atrofida, yuz +z tomonga qaragan. */
export const SpacePanda3D: React.FC<PandaProps> = ({
  position = [0, 0, 0], rotation = [0, 0, 0], scale = 1, mouth = 'smile', wave = 0, armR = 0.25, armL = 0.25,
  flame = 0, helmet = true, jetpack = true, brow = 0.3, look = [0, 0], floatAmt = 0, seed = 0, legs = 0, popAt,
}) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = popAt === undefined ? 1 : spring({ frame: f - popAt * fps, fps, config: { damping: 9, stiffness: 120 } });
  const blink = (f + seed * 37) % 95 < 4 ? 0.12 : 1;
  const bob = Math.sin(f * 0.07 + seed) * 0.07 * floatAmt;
  const sway = Math.sin(f * 0.05 + seed) * 0.06 * floatAmt;
  const thR = wave * (2.45 + Math.sin(f * 0.55) * 0.4) + (1 - wave) * (armR + Math.sin(f * 0.08 + seed) * 0.1 * floatAmt);
  const thL = -(armL + Math.cos(f * 0.07 + seed) * 0.12 * floatAmt);
  const open = 0.35 + Math.abs(Math.sin(f * 0.6)) * 0.75;
  const lk = (k: number): V3 => [look[0] * 0.03 * k, look[1] * 0.03 * k, 0];
  const kick = Math.sin(f * 0.35) * legs;

  const Eye: React.FC<{ x: number }> = ({ x }) => (
    <group position={[x, 1.1, 0.6]} scale={[1, blink, 1]}>
      <Blob r={0.095} color="#ffffff" o={0} p={[0, 0, 0.09]} s={[1, 1.15, 0.6]} />
      <Blob r={0.062} color="#15101c" o={0} p={[look[0] * 0.03, look[1] * 0.03, 0.15]} s={[1, 1.1, 0.5]} />
      <Blob r={0.022} color="#ffffff" o={0} p={[look[0] * 0.03 + 0.02, look[1] * 0.03 + 0.03, 0.175]} />
    </group>
  );

  return (
    <group position={position} rotation={rotation} scale={scale * Math.max(0.001, pop)}>
      <group position={[0, 1.0 + bob, 0]} rotation={[0, 0, sway]}>
        {/* jetpack */}
        {jetpack && (
          <group position={[0, 0.12, -0.74]}>
            {[-1, 1].map((s) => (
              <group key={s} position={[s * 0.27, 0, 0]}>
                <Caps r={0.2} len={0.62} color="#f4f6fb" />
                <mesh position={[0, 0.14, 0]}><cylinderGeometry args={[0.205, 0.205, 0.1, 20]} /><Toon color="#ff4d5e" /></mesh>
                <mesh position={[0, -0.5, 0]}><cylinderGeometry args={[0.13, 0.19, 0.2, 20]} /><Toon color="#6f7685" /></mesh>
                <mesh position={[0, 0.5, 0]}><sphereGeometry args={[0.14, 16, 12]} /><Toon color="#ff4d5e" /></mesh>
                {flame > 0.01 && <Flame k={flame} f={f} idx={s} />}
              </group>
            ))}
          </group>
        )}
        {/* oyoqlar */}
        <Caps r={0.21} len={0.28} color={BLACK} p={[-0.3, -0.62 + kick * 0.1, 0.1]} rot={[kick * 0.5, 0, 0.06]} />
        <Caps r={0.21} len={0.28} color={BLACK} p={[0.3, -0.62 - kick * 0.1, 0.1]} rot={[-kick * 0.5, 0, -0.06]} />
        {/* tana */}
        <Blob r={0.7} color={WHITE} s={[1, 1.04, 0.92]} />
        {/* ko'krak paneli (kosmonavt) */}
        <group position={[0, 0.08, 0.6]}>
          <mesh><boxGeometry args={[0.46, 0.3, 0.1]} /><Toon color="#8f98aa" /></mesh>
          <mesh position={[-0.12, 0.03, 0.06]}><sphereGeometry args={[0.04, 10, 8]} /><meshBasicMaterial color="#5cf2a0" /></mesh>
          <mesh position={[0.0, 0.03, 0.06]}><sphereGeometry args={[0.04, 10, 8]} /><meshBasicMaterial color="#ff5d6c" /></mesh>
          <mesh position={[0.12, 0.03, 0.06]}><sphereGeometry args={[0.04, 10, 8]} /><meshBasicMaterial color="#ffd54a" /></mesh>
        </group>
        {/* qo'llar */}
        <group position={[0.66, 0.32, 0]} rotation={[0, 0, thR]}><Caps r={0.18} len={0.42} color={BLACK} p={[0, -0.36, 0]} /></group>
        <group position={[-0.66, 0.32, 0]} rotation={[0, 0, thL]}><Caps r={0.18} len={0.42} color={BLACK} p={[0, -0.36, 0]} /></group>
        {/* yoqa */}
        <mesh position={[0, 0.58, 0]} rotation={[Math.PI / 2, 0, 0]}><torusGeometry args={[0.55, 0.12, 12, 32]} /><Toon color="#dfe6f2" /></mesh>
        {/* bosh */}
        <Blob r={0.72} color={WHITE} p={[0, 1.08, 0]} s={[1.12, 1, 1]} />
        <Blob r={0.22} color={BLACK} p={[-0.56, 1.7, -0.05]} />
        <Blob r={0.22} color={BLACK} p={[0.56, 1.7, -0.05]} />
        <Blob r={0.19} color="#4a3a52" o={0} p={[-0.56, 1.7, 0.1]} s={[0.8, 0.8, 0.5]} />
        <Blob r={0.19} color="#4a3a52" o={0} p={[0.56, 1.7, 0.1]} s={[0.8, 0.8, 0.5]} />
        <Blob r={0.2} color={BLACK} o={0} p={[-0.3, 1.1, 0.6]} s={[0.9, 1.3, 0.5]} rot={[0, 0, 0.45]} />
        <Blob r={0.2} color={BLACK} o={0} p={[0.3, 1.1, 0.6]} s={[0.9, 1.3, 0.5]} rot={[0, 0, -0.45]} />
        <Eye x={-0.3} /><Eye x={0.3} />
        {/* qoshlar */}
        <Caps r={0.022} len={0.14} color={BLACK} o={0} p={[-0.3, 1.44 + brow * 0.06, 0.62]} rot={[0, 0, Math.PI / 2 + 0.2 + brow * 0.35]} />
        <Caps r={0.022} len={0.14} color={BLACK} o={0} p={[0.3, 1.44 + brow * 0.06, 0.62]} rot={[0, 0, Math.PI / 2 - 0.2 - brow * 0.35]} />
        <Blob r={0.085} color={BLACK} o={0} p={[0, 0.95, 0.74]} s={[1.35, 0.9, 0.9]} />
        <Blob r={0.09} color="#ff9fb7" o={0} p={[-0.52, 0.84, 0.52]} s={[1.2, 0.8, 0.4]} />
        <Blob r={0.09} color="#ff9fb7" o={0} p={[0.52, 0.84, 0.52]} s={[1.2, 0.8, 0.4]} />
        {/* og'iz */}
        {mouth === 'smile' && <mesh position={[0, 0.9, 0.72]} rotation={[0, 0, Math.PI]}><torusGeometry args={[0.1, 0.02, 8, 20, Math.PI]} /><meshBasicMaterial color={OUT} /></mesh>}
        {mouth === 'o' && (<group position={[0, 0.8, 0.72]}><Blob r={0.075} color="#3a1020" o={0} s={[1, 1.3, 0.5]} /><Blob r={0.04} color="#ff7b93" o={0} p={[0, -0.03, 0.02]} s={[1.2, 0.7, 0.4]} /></group>)}
        {mouth === 'talk' && (<group position={[0, 0.82, 0.72]}><Blob r={0.08} color="#3a1020" o={0} s={[1.3, open, 0.5]} /><Blob r={0.045} color="#ff7b93" o={0} p={[0, -0.03 * open, 0.02]} s={[1.3, 0.6 * open, 0.4]} /></group>)}
        {/* shlem */}
        {helmet && (
          <group position={[0, 1.08, 0.04]}>
            <mesh renderOrder={10}><sphereGeometry args={[1.05, 40, 28]} />
              <meshPhysicalMaterial color="#bfe9ff" transparent opacity={0.2} roughness={0.05} metalness={0} clearcoat={1} clearcoatRoughness={0.05} ior={1.45} depthWrite={false} />
            </mesh>
            <mesh renderOrder={11} position={[-0.5, 0.55, 0.6]} scale={[1.7, 0.7, 0.3]} rotation={[0, 0, 0.6]}><sphereGeometry args={[0.15, 16, 12]} /><meshBasicMaterial color="#ffffff" transparent opacity={0.6} depthWrite={false} /></mesh>
            <mesh renderOrder={11} position={[0.55, -0.25, 0.65]} scale={[0.6, 0.6, 0.2]}><sphereGeometry args={[0.1, 12, 10]} /><meshBasicMaterial color="#ffffff" transparent opacity={0.4} depthWrite={false} /></mesh>
          </group>
        )}
      </group>
    </group>
  );
};

/** Oleviy: konus + zarrachalar */
const Flame: React.FC<{ k: number; f: number; idx: number }> = ({ k, f, idx }) => {
  const h = (0.8 + Math.sin(f * 1.7 + idx) * 0.12 + Math.sin(f * 2.9) * 0.07) * k;
  return (
    <group position={[0, -0.62, 0]}>
      <mesh position={[0, -h / 2, 0]} rotation={[Math.PI, 0, 0]}><coneGeometry args={[0.15 * (0.6 + 0.4 * k), h, 14]} /><meshBasicMaterial color="#ff8a2a" transparent opacity={0.92} /></mesh>
      <mesh position={[0, -h * 0.35, 0]} rotation={[Math.PI, 0, 0]}><coneGeometry args={[0.085, h * 0.7, 12]} /><meshBasicMaterial color="#fff2a8" /></mesh>
      {Array.from({ length: 9 }, (_, j) => {
        const u = (f * 0.07 + j / 9 + idx * 0.31) % 1;
        const sx = Math.sin(j * 12.9 + idx) * 0.12 * u;
        return (
          <mesh key={j} position={[sx, -0.2 - u * 1.9 * k, Math.cos(j * 7.7) * 0.08 * u]} scale={0.1 * (1 - u * 0.7) * k + 0.001}>
            <sphereGeometry args={[1, 8, 6]} /><meshBasicMaterial color={u < 0.4 ? '#ffb347' : '#c9ccd8'} transparent opacity={(1 - u) * 0.85} />
          </mesh>
        );
      })}
    </group>
  );
};
export default SpacePanda3D;
