import React, { useMemo } from 'react';
import * as THREE from 'three';
import { Blob, Caps, Toon, OUT } from '../lib/mat';
import { rng, V3 } from '../lib/anim';

/* ---------- Oy yuzasi ---------- */
const CR: [number, number, number][] = [[-3.6, -2.2, 1.3], [4.2, -3.4, 1.7], [-7, -6.5, 2.3], [8, -9, 2.8], [0.5, -14, 3.2], [-10, -12, 3.2], [3.2, 3.6, 1.0], [-5.5, 3.2, 1.4], [11, 1, 2], [-13, -2, 2.4], [14, -5, 1.5], [-2, -22, 4]];
export const Moon: React.FC<{ color?: string; craterAt?: [number, number, number] }> = ({ color = '#cfcfd9' }) => {
  const rocks = useMemo(() => { const r = rng(5); return Array.from({ length: 26 }, () => ({ x: (r() - 0.5) * 34, z: -r() * 26 + 4, s: 0.12 + r() * 0.3, ry: r() * 6 })); }, []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}><circleGeometry args={[170, 64]} /><Toon color={color} /></mesh>
      {CR.map(([x, z, r], i) => (
        <group key={i} position={[x, 0, z]}>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]}><circleGeometry args={[r, 40]} /><Toon color="#a1a1ae" /></mesh>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.03, 0]}><circleGeometry args={[r * 0.76, 40]} /><Toon color="#b6b6c3" /></mesh>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.04, 0]}><ringGeometry args={[r * 0.98, r * 1.16, 40]} /><Toon color="#e6e6ee" /></mesh>
        </group>
      ))}
      {rocks.map((k, i) => (
        <mesh key={i} position={[k.x, k.s * 0.4, k.z]} rotation={[0, k.ry, 0]} scale={[1.3, 0.8, 1]}><dodecahedronGeometry args={[k.s, 0]} /><Toon color="#9a9aa7" /></mesh>
      ))}
    </group>
  );
};

/* ---------- Yer sayyorasi ---------- */
let earthTex: THREE.CanvasTexture | null = null;
const makeEarth = () => {
  if (earthTex) return earthTex;
  const c = document.createElement('canvas'); c.width = 1024; c.height = 512;
  const g = c.getContext('2d')!; const r = rng(11);
  g.fillStyle = '#2f7de6'; g.fillRect(0, 0, 1024, 512);
  g.fillStyle = '#58c767';
  for (let k = 0; k < 14; k++) { const cx = r() * 1024, cy = 90 + r() * 330; for (let j = 0; j < 9; j++) { g.beginPath(); g.ellipse(cx + (r() - 0.5) * 120, cy + (r() - 0.5) * 70, 30 + r() * 55, 18 + r() * 38, r() * 3, 0, 6.3); g.fill(); } }
  g.fillStyle = '#fff'; g.fillRect(0, 0, 1024, 26); g.fillRect(0, 486, 1024, 26);
  g.fillStyle = 'rgba(255,255,255,0.8)';
  for (let k = 0; k < 26; k++) { g.beginPath(); g.ellipse(r() * 1024, 40 + r() * 430, 40 + r() * 70, 8 + r() * 14, 0, 0, 6.3); g.fill(); }
  earthTex = new THREE.CanvasTexture(c); earthTex.colorSpace = THREE.SRGBColorSpace; return earthTex;
};
export const Earth: React.FC<{ position: V3; r?: number; T: number }> = ({ position, r = 3, T }) => (
  <group position={position}>
    <mesh rotation={[0.3, T * 0.06, 0.1]}><sphereGeometry args={[r, 48, 32]} /><meshBasicMaterial map={makeEarth()} /></mesh>
    <mesh scale={1.08}><sphereGeometry args={[r, 32, 24]} /><meshBasicMaterial color="#6fb6ff" transparent opacity={0.22} side={THREE.BackSide} blending={THREE.AdditiveBlending} depthWrite={false} /></mesh>
  </group>
);

/* ---------- Saturn ---------- */
export const Saturn: React.FC<{ position: V3; r?: number }> = ({ position, r = 2.2 }) => (
  <group position={position} rotation={[0.35, 0, -0.3]}>
    <Blob r={r} color="#ecc27c" o={0} />
    <mesh rotation={[Math.PI / 2 - 0.1, 0, 0]}><torusGeometry args={[r * 1.7, r * 0.17, 8, 64]} /><meshBasicMaterial color="#f5dca0" /></mesh>
    <mesh rotation={[Math.PI / 2 - 0.1, 0, 0]}><torusGeometry args={[r * 2.15, r * 0.1, 8, 64]} /><meshBasicMaterial color="#d6a85d" /></mesh>
    <mesh scale={1.25}><sphereGeometry args={[r, 24, 16]} /><meshBasicMaterial color="#ffd58a" transparent opacity={0.12} blending={THREE.AdditiveBlending} depthWrite={false} /></mesh>
  </group>
);

export const Asteroid: React.FC<{ position: V3; s?: number; spin?: number; seed?: number }> = ({ position, s = 1, spin = 0, seed = 0 }) => (
  <mesh position={position} rotation={[spin * 0.7 + seed, spin, seed * 2]} scale={s}>
    <dodecahedronGeometry args={[0.7, 0]} /><meshStandardMaterial color={seed % 2 ? '#a58f7c' : '#8a8f9e'} flatShading roughness={0.9} />
  </mesh>
);

/* ---------- Raketa ---------- */
export const Rocket: React.FC<{ position: V3; rotation?: V3; flame?: number; f?: number; scale?: number }> = ({ position, rotation = [0, 0, 0], flame = 0, f = 0, scale = 1 }) => (
  <group position={position} rotation={rotation} scale={scale}>
    <mesh position={[0, 0.2, 0]}><cylinderGeometry args={[0.58, 0.62, 1.5, 32]} /><Toon color="#fdfdff" /></mesh>
    <mesh position={[0, -0.75, 0]}><cylinderGeometry args={[0.62, 0.66, 0.7, 32]} /><Toon color="#ff4057" /></mesh>
    <mesh position={[0, 1.55, 0]}><coneGeometry args={[0.58, 1.1, 32]} /><Toon color="#ff4057" /></mesh>
    <mesh position={[0, 0.4, 0.5]} rotation={[Math.PI / 2, 0, 0]}><torusGeometry args={[0.27, 0.07, 12, 28]} /><Toon color="#ffd54a" /></mesh>
    <mesh position={[0, 0.4, 0.5]}><sphereGeometry args={[0.24, 20, 14]} /><meshToonMaterial color="#7fd8ff" emissive="#2a8fd0" emissiveIntensity={0.5} /></mesh>
    {[0, 1, 2].map((k) => (
      <group key={k} rotation={[0, (k * Math.PI * 2) / 3, 0]}>
        <mesh position={[0.72, -0.95, 0]} rotation={[0, 0, -0.35]}><boxGeometry args={[0.55, 0.9, 0.1]} /><Toon color="#ff4057" /></mesh>
      </group>
    ))}
    <mesh position={[0, -1.18, 0]}><cylinderGeometry args={[0.3, 0.42, 0.28, 24]} /><Toon color="#6f7685" /></mesh>
    {flame > 0.01 && (
      <group position={[0, -1.3, 0]}>
        <mesh position={[0, -0.9 * flame - Math.sin(f * 1.9) * 0.1, 0]} rotation={[Math.PI, 0, 0]} scale={[1, flame * (1 + Math.sin(f * 2.3) * 0.08), 1]}><coneGeometry args={[0.38, 1.8, 18]} /><meshBasicMaterial color="#ff8a2a" transparent opacity={0.92} /></mesh>
        <mesh position={[0, -0.55 * flame, 0]} rotation={[Math.PI, 0, 0]} scale={[1, flame, 1]}><coneGeometry args={[0.22, 1.1, 14]} /><meshBasicMaterial color="#fff2a8" /></mesh>
      </group>
    )}
  </group>
);

/* ---------- Tutun ---------- */
export const Smoke: React.FC<{ t: number; start: number; dur?: number; n?: number; x: number; spread?: number }> = ({ t, start, dur = 3, n = 34, x, spread = 1 }) => (
  <group>
    {Array.from({ length: n }, (_, k) => {
      const age = t - (start + k * 0.06);
      if (age < 0 || age > dur) return null;
      const a = k * 2.399, rad = age * (1.2 + (k % 4) * 0.35) * spread, u = age / dur;
      return (
        <mesh key={k} position={[x + Math.cos(a) * rad, 0.25 + age * 0.35 + (k % 3) * 0.1, Math.sin(a) * rad * 0.7]} scale={0.3 + age * 0.55}>
          <sphereGeometry args={[1, 14, 10]} /><meshBasicMaterial color={u < 0.2 ? '#ffd9a0' : '#eef0f8'} transparent opacity={(1 - u) * 0.85} depthWrite={false} />
        </mesh>
      );
    })}
  </group>
);

/* ---------- Begona ---------- */
export const Alien: React.FC<{ position: V3; rotation?: V3; scale?: number; f: number; armL?: number; armR?: number; squash?: number; happy?: number }> = ({ position, rotation = [0, 0, 0], scale = 1, f, armL = 0.4, armR = 0.4, squash = 1, happy = 0 }) => {
  const blink = f % 80 < 4 ? 0.15 : 1;
  const eye = (x: number, y: number, z: number) => (
    <group position={[x, y, z]} scale={[1, blink, 1]}>
      <Blob r={0.15} color="#fff" o={0} s={[1, 1, 0.6]} />
      <Blob r={0.08} color="#15101c" o={0} p={[0, 0, 0.07]} s={[1, 1, 0.5]} />
    </group>
  );
  const wob = Math.sin(f * 0.25) * 0.18;
  return (
    <group position={position} rotation={rotation} scale={[scale / Math.sqrt(squash), scale * squash, scale / Math.sqrt(squash)]}>
      <Blob r={0.62} color="#7ddb5a" p={[0, 0.62, 0]} s={[1, 1.05, 0.95]} />
      {eye(-0.25, 0.7, 0.5)}{eye(0.25, 0.7, 0.5)}{eye(0, 0.98, 0.5)}
      <mesh position={[0, 0.42, 0.57]} rotation={[0, 0, Math.PI]}><torusGeometry args={[0.1 + happy * 0.03, 0.022, 8, 18, Math.PI]} /><meshBasicMaterial color={OUT} /></mesh>
      {[-1, 1].map((s) => (
        <group key={s}>
          <group position={[s * 0.2, 1.18, 0]} rotation={[0, 0, -s * (0.35 + wob * s * 0.3)]}>
            <mesh position={[0, 0.3, 0]}><cylinderGeometry args={[0.025, 0.03, 0.6, 8]} /><meshBasicMaterial color={OUT} /></mesh>
            <mesh position={[0, 0.65, 0]}><sphereGeometry args={[0.11, 14, 10]} /><meshBasicMaterial color="#ffe14d" /></mesh>
          </group>
          <Blob r={0.12} color="#6bc94a" p={[s * 0.3, 0.08, 0.05]} s={[1, 0.7, 1.2]} />
        </group>
      ))}
      <group position={[0.58, 0.55, 0]} rotation={[0, 0, armR]}><Caps r={0.09} len={0.22} color="#6bc94a" p={[0, -0.17, 0]} /></group>
      <group position={[-0.58, 0.55, 0]} rotation={[0, 0, -armL]}><Caps r={0.09} len={0.22} color="#6bc94a" p={[0, -0.17, 0]} /></group>
    </group>
  );
};

/* ---------- Donut ---------- */
export const Donut: React.FC<{ position: V3; scale?: number; T: number }> = ({ position, scale = 1, T }) => {
  const sp = useMemo(() => { const r = rng(3); return Array.from({ length: 16 }, (_, i) => ({ a: r() * 6.28, rr: 0.3 + r() * 0.25, c: ['#ffe14d', '#5cf2a0', '#7fd8ff', '#ffffff', '#ff5d6c'][i % 5], z: r() * 0.2 })); }, []);
  return (
    <group position={position} scale={scale} rotation={[1.1, T * 0.8, 0.2]}>
      <mesh><torusGeometry args={[0.36, 0.17, 20, 40]} /><meshToonMaterial color="#e9a35a" /></mesh>
      <mesh position={[0, 0, 0.05]}><torusGeometry args={[0.36, 0.175, 20, 40]} /><meshToonMaterial color="#ff7bb5" emissive="#ff3d94" emissiveIntensity={0.55} /></mesh>
      {sp.map((s, i) => (
        <mesh key={i} position={[Math.cos(s.a) * (0.3 + s.z), Math.sin(s.a) * (0.3 + s.z), 0.2]} rotation={[0, 0, s.a]}><capsuleGeometry args={[0.018, 0.07, 4, 6]} /><meshBasicMaterial color={s.c} /></mesh>
      ))}
      <mesh scale={1.8}><sphereGeometry args={[0.5, 16, 12]} /><meshBasicMaterial color="#ff8ec9" transparent opacity={0.16} blending={THREE.AdditiveBlending} depthWrite={false} /></mesh>
    </group>
  );
};

/* ---------- Bayroq ---------- */
let pawTex: THREE.CanvasTexture | null = null;
const makePaw = () => {
  if (pawTex) return pawTex;
  const c = document.createElement('canvas'); c.width = 512; c.height = 340;
  const g = c.getContext('2d')!;
  g.fillStyle = '#ffffff'; g.fillRect(0, 0, 512, 340);
  g.strokeStyle = '#ff4057'; g.lineWidth = 22; g.strokeRect(11, 11, 490, 318);
  g.fillStyle = '#26212e';
  g.beginPath(); g.ellipse(256, 215, 82, 68, 0, 0, 6.3); g.fill();
  [[150, 150, -0.5], [215, 108, -0.2], [297, 108, 0.2], [362, 150, 0.5]].forEach(([x, y, a]) => { g.beginPath(); g.ellipse(x, y, 30, 40, a, 0, 6.3); g.fill(); });
  pawTex = new THREE.CanvasTexture(c); pawTex.colorSpace = THREE.SRGBColorSpace; return pawTex;
};
export const Flag: React.FC<{ position: V3; T: number; y?: number }> = ({ position, T, y = 0 }) => (
  <group position={[position[0], position[1] + y, position[2]]}>
    <mesh position={[0, 1.3, 0]}><cylinderGeometry args={[0.04, 0.04, 2.6, 10]} /><Toon color="#e8ebf2" /></mesh>
    <mesh position={[0, 2.62, 0]}><sphereGeometry args={[0.08, 12, 10]} /><Toon color="#ffd54a" /></mesh>
    <mesh position={[0.62, 2.1, 0]} rotation={[0, Math.sin(T * 2.2) * 0.14, Math.sin(T * 1.7) * 0.03]}><planeGeometry args={[1.2, 0.8, 12, 8]} /><meshBasicMaterial map={makePaw()} side={THREE.DoubleSide} /></mesh>
  </group>
);

/* ---------- Banner ---------- */
let banTex: THREE.CanvasTexture | null = null;
const makeBanner = () => {
  if (banTex) return banTex;
  const c = document.createElement('canvas'); c.width = 1536; c.height = 384;
  const g = c.getContext('2d')!;
  g.fillStyle = '#ffffff'; g.beginPath(); g.roundRect(8, 8, 1520, 368, 64); g.fill();
  g.strokeStyle = '#ff4057'; g.lineWidth = 18; g.stroke();
  g.fillStyle = '#e5261f'; g.font = '700 150px Geist, "Noto Color Emoji", sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText('Obuna boʻling! 🔔', 768, 200);
  banTex = new THREE.CanvasTexture(c); banTex.colorSpace = THREE.SRGBColorSpace; return banTex;
};
export const Banner: React.FC<{ position: V3; T: number; w?: number }> = ({ position, T, w = 6 }) => (
  <group position={position}>
    <mesh rotation={[0, Math.sin(T * 5) * 0.06, Math.sin(T * 7) * 0.02]}><planeGeometry args={[w, w / 4, 16, 4]} /><meshBasicMaterial map={makeBanner()} side={THREE.DoubleSide} transparent /></mesh>
    <mesh position={[w / 2 + 0.55, 0, 0]} rotation={[0, 0, Math.PI / 2]}><cylinderGeometry args={[0.012, 0.012, 1.1, 6]} /><meshBasicMaterial color="#e8ebf2" /></mesh>
  </group>
);
