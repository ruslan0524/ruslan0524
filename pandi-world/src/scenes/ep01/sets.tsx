import React, { useMemo } from 'react';
import * as THREE from 'three';
import { Toon } from '../../lib/mat';
import { rng, V3 } from '../../lib/anim';

/** Bayram bayroqchalari ("Butunjahon ko'rgazmasi" muhiti) */
export const Bunting: React.FC<{ a: V3; b: V3; sag?: number; n?: number; seed?: number }> = ({ a, b, sag = 0.9, n = 26, seed = 1 }) => {
  const cols = ['#ff4d5e', '#ffd23f', '#3ec6e0', '#ffffff', '#7bd65b', '#ff8a3d', '#a56bff'];
  const r = useMemo(() => rng(seed), [seed]);
  const flags = useMemo(() => Array.from({ length: n }, (_, i) => ({ s: (i + 0.5) / n, c: cols[Math.floor(r() * cols.length)] })), [n, r]);
  const at = (s: number): V3 => [a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s - Math.sin(Math.PI * s) * sag, a[2] + (b[2] - a[2]) * s];
  return (
    <group>
      {flags.map((f, i) => { const p = at(f.s); return <mesh key={i} position={[p[0], p[1] - 0.22, p[2]]} rotation={[Math.PI, 0, 0.1]}><coneGeometry args={[0.24, 0.5, 3]} /><Toon color={f.c} /></mesh>; })}
      {[a, b].map((p, i) => <mesh key={i} position={[p[0], p[1] / 2, p[2]]}><cylinderGeometry args={[0.07, 0.09, p[1], 6]} /><Toon color="#6a5750" /></mesh>)}
    </group>
  );
};

/** Eyfel minorasining ko'rik maydonchasi: temir pol va panjara */
export const Platform: React.FC = () => (
  <group>
    <mesh position={[0, -0.2, 0.4]}><boxGeometry args={[16, 0.4, 6.6]} /><Toon color="#a39286" /></mesh>
    <mesh position={[0, -0.45, 0.4]}><boxGeometry args={[16.4, 0.2, 7]} /><Toon color="#4d3f3a" /></mesh>
    {Array.from({ length: 15 }, (_, i) => <mesh key={'pl' + i} position={[-7 + i, 0.005, 0.4]}><boxGeometry args={[0.05, 0.01, 6.6]} /><meshBasicMaterial color="#6f6058" /></mesh>)}
    <mesh position={[0, 1.1, -2.9]}><boxGeometry args={[16, 0.13, 0.13]} /><Toon color="#4d3f3a" /></mesh>
    <mesh position={[0, 0.55, -2.9]}><boxGeometry args={[16, 0.07, 0.07]} /><Toon color="#4d3f3a" /></mesh>
    {Array.from({ length: 12 }, (_, i) => <mesh key={i} position={[-7.5 + i * 1.36, 0.55, -2.9]}><boxGeometry args={[0.1, 1.1, 0.1]} /><Toon color="#4d3f3a" /></mesh>)}
  </group>
);

/** Pastdagi Parij: Sena daryosi (egri chiziq), ko'priklar va uylar */
const riverX = (z: number) => 16 * Math.sin((-z - 30) * 0.028) - 4;
export const SeineCity: React.FC<{ y?: number }> = ({ y = -24 }) => {
  const parts = useMemo(() => {
    const r = rng(11); const segs: { x: number; z: number; ry: number; len: number }[] = [];
    for (let z = -32; z > -190; z -= 6) { const x0 = riverX(z), x1 = riverX(z - 6); segs.push({ x: (x0 + x1) / 2, z: z - 3, ry: Math.atan2(x1 - x0, 6), len: Math.hypot(x1 - x0, 6) + 0.4 }); }
    const blds: { x: number; z: number; w: number; h: number; d: number; c: string; roof: string }[] = [];
    const palette = ['#f1e3c4', '#efd9b6', '#f6ead2', '#e8d3b0'], roofs = ['#4a5568', '#5b4a6b', '#45566b'];
    for (let z = -34; z > -190; z -= 5) for (let x = -90; x < 90; x += 6) {
      if (Math.abs(x + r() * 3 - riverX(z)) < 11) continue;
      if (r() < 0.12) continue;
      blds.push({ x: x + r() * 2.5, z: z + r() * 2, w: 3.2 + r() * 2, h: 3 + r() * 7, d: 3.2 + r() * 2, c: palette[Math.floor(r() * 4)], roof: roofs[Math.floor(r() * 3)] });
    }
    const bridges = [-52, -88, -126].map((z) => ({ x: riverX(z), z }));
    return { segs, blds, bridges };
  }, []);
  return (
    <group position={[0, y, 0]}>
      <mesh rotation={[-Math.PI / 2, 0, 0]}><planeGeometry args={[400, 400]} /><Toon color="#9bc58a" /></mesh>
      {parts.segs.map((s, i) => (
        <group key={i} position={[s.x, 0.05, s.z]} rotation={[0, s.ry, 0]}>
          <mesh><boxGeometry args={[15, 0.1, s.len]} /><meshBasicMaterial color="#d9cfc0" /></mesh>
          <mesh position={[0, 0.06, 0]}><boxGeometry args={[12, 0.1, s.len]} /><meshBasicMaterial color="#4fa8e6" /></mesh>
        </group>
      ))}
      {parts.bridges.map((b, i) => <mesh key={i} position={[b.x, 0.5, b.z]}><boxGeometry args={[17, 0.6, 3]} /><Toon color="#b8a88e" /></mesh>)}
      {parts.blds.map((b, i) => (
        <group key={i} position={[b.x, 0, b.z]}>
          <mesh position={[0, b.h / 2, 0]}><boxGeometry args={[b.w, b.h, b.d]} /><Toon color={b.c} /></mesh>
          <mesh position={[0, b.h + 0.4, 0]}><boxGeometry args={[b.w * 1.04, 0.8, b.d * 1.04]} /><Toon color={b.roof} /></mesh>
        </group>
      ))}
    </group>
  );
};
export const _unused = THREE;
