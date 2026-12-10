import React from 'react';
import * as THREE from 'three';
import type { V3 } from './anim';

export const OUT = '#1c1526';
let gm: THREE.DataTexture | null = null;
export const gradient = () => {
  if (!gm) {
    gm = new THREE.DataTexture(new Uint8Array([85, 165, 255]), 3, 1, THREE.RedFormat);
    gm.minFilter = gm.magFilter = THREE.NearestFilter; gm.needsUpdate = true;
  }
  return gm;
};
export const Toon: React.FC<{ color: string; emissive?: string; ei?: number; opacity?: number }> = ({ color, emissive, ei = 0, opacity }) => (
  <meshToonMaterial color={color} gradientMap={gradient()} emissive={emissive ?? '#000000'} emissiveIntensity={ei} transparent={opacity !== undefined} opacity={opacity ?? 1} />
);
/** Kontur bilan toon shar */
export const Blob: React.FC<{ r?: number; color: string; p?: V3; s?: V3; rot?: V3; o?: number; emissive?: string; ei?: number }> = ({ r = 1, color, p = [0, 0, 0], s = [1, 1, 1], rot = [0, 0, 0], o = 0.04, emissive, ei = 0 }) => (
  <group position={p} scale={s} rotation={rot}>
    <mesh><sphereGeometry args={[r, 32, 24]} /><Toon color={color} emissive={emissive} ei={ei} /></mesh>
    {o > 0 && <mesh scale={1 + o / r}><sphereGeometry args={[r, 24, 16]} /><meshBasicMaterial color={OUT} side={THREE.BackSide} /></mesh>}
  </group>
);
export const Caps: React.FC<{ r?: number; len?: number; color: string; p?: V3; rot?: V3; o?: number }> = ({ r = 0.2, len = 0.5, color, p = [0, 0, 0], rot = [0, 0, 0], o = 0.035 }) => (
  <group position={p} rotation={rot}>
    <mesh><capsuleGeometry args={[r, len, 8, 20]} /><Toon color={color} /></mesh>
    {o > 0 && <mesh><capsuleGeometry args={[r + o, len, 6, 14]} /><meshBasicMaterial color={OUT} side={THREE.BackSide} /></mesh>}
  </group>
);
