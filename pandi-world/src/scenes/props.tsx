import React, { useMemo } from 'react';
import * as THREE from 'three';
import { Blob, Caps, Toon, OUT } from '../lib/mat';
import { rng, V3, clamp } from '../lib/anim';

/* ---------- Osmon ---------- */
const skyCache: Record<string, THREE.CanvasTexture> = {};
export const SkyDome: React.FC<{ top: string; mid?: string; bottom: string }> = ({ top, mid, bottom }) => {
  const key = top + (mid ?? '') + bottom;
  if (!skyCache[key]) {
    const c = document.createElement('canvas'); c.width = 8; c.height = 256;
    const g = c.getContext('2d')!; const gr = g.createLinearGradient(0, 0, 0, 256);
    gr.addColorStop(0, top); if (mid) gr.addColorStop(0.55, mid); gr.addColorStop(1, bottom);
    g.fillStyle = gr; g.fillRect(0, 0, 8, 256);
    const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; skyCache[key] = tx;
  }
  return <mesh><sphereGeometry args={[160, 24, 16]} /><meshBasicMaterial map={skyCache[key]} side={THREE.BackSide} fog={false} depthWrite={false} /></mesh>;
};
export const Sun: React.FC<{ position: V3; r?: number; color?: string }> = ({ position, r = 5, color = '#fff2b8' }) => (
  <group position={position}>
    <mesh><sphereGeometry args={[r, 24, 16]} /><meshBasicMaterial color={color} fog={false} /></mesh>
    <mesh scale={1.7}><sphereGeometry args={[r, 24, 16]} /><meshBasicMaterial color={color} transparent opacity={0.22} blending={THREE.AdditiveBlending} depthWrite={false} fog={false} /></mesh>
    <mesh scale={2.8}><sphereGeometry args={[r, 24, 16]} /><meshBasicMaterial color={color} transparent opacity={0.1} blending={THREE.AdditiveBlending} depthWrite={false} fog={false} /></mesh>
  </group>
);
export const Ground: React.FC<{ color: string; r?: number; y?: number }> = ({ color, r = 120, y = 0 }) => (
  <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, y, 0]}><circleGeometry args={[r, 64]} /><Toon color={color} /></mesh>
);
export const Shadow: React.FC<{ position: V3; r?: number; o?: number }> = ({ position, r = 0.9, o = 0.3 }) => (
  <mesh position={[position[0], position[1] + 0.012, position[2]]} rotation={[-Math.PI / 2, 0, 0]} scale={[1, 0.7, 1]}><circleGeometry args={[r, 28]} /><meshBasicMaterial color="#1d3a1f" transparent opacity={o} depthWrite={false} /></mesh>
);
export const GrassTufts: React.FC<{ n?: number; area?: number; seed?: number; color?: string; zMin?: number }> = ({ n = 60, area = 14, seed = 3, color = '#58b84e', zMin = -8 }) => {
  const items = useMemo(() => { const r = rng(seed); return Array.from({ length: n }, () => ({ x: (r() - 0.5) * area * 2, z: zMin + r() * (area + 6), s: 0.15 + r() * 0.25, a: r() * 6 })); }, [n, area, seed, zMin]);
  return <group>{items.map((k, i) => (
    <group key={i} position={[k.x, 0, k.z]} rotation={[0, k.a, 0]} scale={k.s}>
      {[-0.4, 0, 0.4].map((d, j) => <mesh key={j} position={[d, 0.5, 0]} rotation={[0, 0, d * 0.7]}><coneGeometry args={[0.16, 1.3, 4]} /><Toon color={color} /></mesh>)}
    </group>))}</group>;
};

/* ---------- Bambuk ---------- */
export const Bamboo: React.FC<{ position: V3; h?: number; T: number; seed?: number; tone?: string }> = ({ position, h = 9, T, seed = 0, tone = '#6bc04f' }) => {
  const n = Math.round(h / 1.1);
  const sway = Math.sin(T * 0.6 + seed) * 0.012;
  return (
    <group position={position} rotation={[0, seed, sway]}>
      {Array.from({ length: n }, (_, i) => (
        <group key={i} position={[0, i * 1.1 + 0.55, 0]}>
          <mesh><cylinderGeometry args={[0.13, 0.14, 1.04, 10]} /><Toon color={i % 2 ? tone : '#5eb046'} /></mesh>
          <mesh position={[0, 0.54, 0]}><torusGeometry args={[0.145, 0.03, 6, 14]} /><Toon color="#3f8c35" /></mesh>
        </group>
      ))}
      {[0.55, 0.8, 0.95].map((u, k) => (
        <group key={k} position={[0, h * u, 0]} rotation={[0, k * 2.1 + seed, 0]}>
          {[0, 1, 2].map((j) => (
            <group key={j} rotation={[0, j * 2.1, 1.0 + Math.sin(T * 1.2 + j + k) * 0.05]}><mesh position={[0.55, 0, 0]} rotation={[0, 0, -Math.PI / 2]}><coneGeometry args={[0.12, 1.1, 4]} /><Toon color="#7ad05c" /></mesh></group>
          ))}
        </group>
      ))}
    </group>
  );
};
export const Pollen: React.FC<{ T: number; n?: number; spread?: V3; center?: V3; color?: string; seed?: number }> = ({ T, n = 40, spread = [8, 5, 6], center = [0, 3, 0], color = '#fff6c0', seed = 9 }) => {
  const items = useMemo(() => { const r = rng(seed); return Array.from({ length: n }, () => ({ x: r(), y: r(), z: r(), p: r() * 6, s: 0.02 + r() * 0.035 })); }, [n, seed]);
  return <group>{items.map((k, i) => (
    <mesh key={i} position={[center[0] + (k.x - 0.5) * spread[0] + Math.sin(T * 0.5 + k.p) * 0.4, center[1] + (((k.y + T * 0.03 * (1 + k.s * 10)) % 1) - 0.5) * spread[1], center[2] + (k.z - 0.5) * spread[2]]} scale={k.s * (0.6 + 0.4 * Math.sin(T * 2 + k.p))}>
      <sphereGeometry args={[1, 6, 5]} /><meshBasicMaterial color={color} transparent opacity={0.85} />
    </mesh>))}</group>;
};
export const Butterfly: React.FC<{ position: V3; T: number; seed?: number; color?: string }> = ({ position, T, seed = 0, color = '#ff9a3c' }) => {
  const w = Math.sin(T * 14 + seed) * 0.9;
  const p: V3 = [position[0] + Math.sin(T * 0.8 + seed) * 0.8, position[1] + Math.sin(T * 1.3 + seed * 2) * 0.4, position[2] + Math.cos(T * 0.7 + seed) * 0.5];
  return (
    <group position={p} rotation={[0.5, Math.sin(T + seed) * 0.8, 0]} scale={0.2}>
      <mesh rotation={[0, 0, w]} position={[0.35, 0, 0]}><circleGeometry args={[0.45, 12]} /><meshBasicMaterial color={color} side={THREE.DoubleSide} /></mesh>
      <mesh rotation={[0, 0, -w]} position={[-0.35, 0, 0]}><circleGeometry args={[0.45, 12]} /><meshBasicMaterial color={color} side={THREE.DoubleSide} /></mesh>
      <mesh><capsuleGeometry args={[0.05, 0.35, 3, 6]} /><meshBasicMaterial color="#2a2530" /></mesh>
    </group>
  );
};
export const Sparkles: React.FC<{ position: V3; T: number; t0: number; n?: number; r?: number; color?: string; dur?: number }> = ({ position, T, t0, n = 14, r = 1.2, color = '#ffe27a', dur = 1.6 }) => {
  const u = (T - t0) / dur; if (u < 0 || u > 1) return null;
  return <group position={position}>{Array.from({ length: n }, (_, i) => {
    const a = (i / n) * 6.283 + i, d = r * (0.3 + 0.7 * ((i * 37) % 10) / 10) * (0.4 + u);
    const s = 0.1 * (1 - u) * (0.6 + ((i * 13) % 5) / 5);
    return <mesh key={i} position={[Math.cos(a) * d, Math.sin(a) * d * 0.9 + u * 0.4, 0.2]} rotation={[0, 0, a]} scale={s}><octahedronGeometry args={[1, 0]} /><meshBasicMaterial color={i % 3 ? color : '#ffffff'} transparent opacity={clamp(1 - u)} /></mesh>;
  })}</group>;
};

/* ---------- Xarita ---------- */
const mapCache: Record<string, THREE.CanvasTexture> = {};
export type MapKind = 'old' | 'paris' | 'egypt';
export const makeMap = (kind: MapKind) => {
  if (mapCache[kind]) return mapCache[kind];
  const W = 1100, H = 760; const c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d')!;
  const gr = g.createRadialGradient(W / 2, H / 2, 80, W / 2, H / 2, 620); gr.addColorStop(0, '#f6e2b0'); gr.addColorStop(1, '#d6b274');
  g.fillStyle = gr; g.fillRect(0, 0, W, H);
  const r = rng(77); g.globalAlpha = 0.12; g.fillStyle = '#6b4a1e';
  for (let i = 0; i < 70; i++) { g.beginPath(); g.arc(r() * W, r() * H, 6 + r() * 26, 0, 6.3); g.fill(); }
  g.globalAlpha = 1;
  // materiklar (soddalashtirilgan)
  const land = (pts: [number, number][], col = '#8fbf6a') => { g.fillStyle = col; g.strokeStyle = '#5a7f3e'; g.lineWidth = 5; g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); g.fill(); g.stroke(); };
  land([[120, 160], [260, 110], [380, 150], [420, 250], [350, 330], [230, 360], [140, 290]]);            // Shim. Amerika
  land([[300, 400], [380, 390], [420, 480], [400, 620], [340, 690], [300, 560]]);                       // Jan. Amerika
  land([[470, 150], [560, 120], [640, 140], [650, 200], [590, 240], [500, 230]], '#9fcf72');            // Yevropa
  land([[500, 270], [610, 260], [680, 330], [660, 470], [600, 600], [540, 520], [500, 380]], '#d9b86a'); // Afrika
  land([[680, 130], [820, 100], [960, 150], [990, 280], [900, 340], [780, 300], [690, 240]], '#8fbf6a');  // Osiyo
  land([[880, 520], [980, 500], [1020, 580], [940, 640]], '#9fcf72');
  // Xitoy (boshlanish) va marshrut
  const CN: [number, number] = [860, 250], PAR: [number, number] = [540, 190], EG: [number, number] = [590, 330];
  g.fillStyle = '#e34b4b'; g.beginPath(); g.arc(CN[0], CN[1], 14, 0, 6.3); g.fill();
  g.font = '700 30px sans-serif'; g.fillStyle = '#5a3a14'; g.fillText('Xitoy', CN[0] - 30, CN[1] + 46);
  g.setLineDash([16, 14]); g.lineWidth = 7; g.strokeStyle = '#d4542a';
  if (kind !== 'old') { g.beginPath(); g.moveTo(CN[0], CN[1]); g.quadraticCurveTo(700, 40, PAR[0], PAR[1]); g.stroke(); }
  if (kind === 'egypt') { g.beginPath(); g.moveTo(PAR[0], PAR[1]); g.quadraticCurveTo(480, 280, EG[0], EG[1]); g.stroke(); }
  g.setLineDash([]);
  const pin = (p: [number, number], col: string) => { g.fillStyle = col; g.beginPath(); g.arc(p[0], p[1] - 30, 26, 0, 6.3); g.fill(); g.beginPath(); g.moveTo(p[0] - 17, p[1] - 14); g.lineTo(p[0] + 17, p[1] - 14); g.lineTo(p[0], p[1] + 8); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.arc(p[0], p[1] - 30, 10, 0, 6.3); g.fill(); };
  if (kind === 'paris' || kind === 'egypt') {
    pin(PAR, '#ff3b5c'); g.fillStyle = '#3b2a1a'; g.font = '700 34px sans-serif'; g.fillText('Parij', PAR[0] - 36, PAR[1] - 80);
    // Eyfel minorasi belgisi
    g.fillStyle = '#4a3a2e'; const ex = PAR[0] + 70, ey = PAR[1] - 70; g.beginPath(); g.moveTo(ex, ey - 70); g.lineTo(ex + 14, ey + 10); g.lineTo(ex + 34, ey + 10); g.lineTo(ex + 14, ey - 12); g.lineTo(ex + 8, ey - 12); g.closePath(); g.fill();
    g.beginPath(); g.moveTo(ex, ey - 70); g.lineTo(ex - 14, ey + 10); g.lineTo(ex - 34, ey + 10); g.lineTo(ex - 14, ey - 12); g.lineTo(ex - 8, ey - 12); g.closePath(); g.fill();
  }
  if (kind === 'egypt') {
    pin(EG, '#ffb020'); g.fillStyle = '#3b2a1a'; g.font = '700 34px sans-serif'; g.fillText('Misr', EG[0] + 36, EG[1] - 40);
    g.fillStyle = '#e7b94a'; g.strokeStyle = '#8a6a20'; g.lineWidth = 4; g.beginPath(); g.moveTo(EG[0] + 80, EG[1] + 60); g.lineTo(EG[0] + 130, EG[1] - 10); g.lineTo(EG[0] + 180, EG[1] + 60); g.closePath(); g.fill(); g.stroke();
  }
  g.strokeStyle = '#8a5a22'; g.lineWidth = 16; g.strokeRect(8, 8, W - 16, H - 16);
  g.fillStyle = '#7a4a1a'; g.font = '700 30px sans-serif'; g.fillText('N', W - 70, 70); g.beginPath(); g.moveTo(W - 60, 85); g.lineTo(W - 74, 125); g.lineTo(W - 46, 125); g.fill();
  const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 4; mapCache[kind] = tx; return tx;
};
let glowTex: THREE.CanvasTexture | null = null;
export const glowTexture = () => {
  if (glowTex) return glowTex;
  const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d')!;
  const gr = g.createRadialGradient(128, 128, 0, 128, 128, 128); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.4, 'rgba(255,255,255,0.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 256, 256); glowTex = new THREE.CanvasTexture(c); return glowTex;
};
export const MapSheet: React.FC<{ position: V3; rotation?: V3; scale?: number; kind: MapKind; kind2?: MapKind; mix?: number; glow?: number; T: number; w?: number }> = ({ position, rotation = [0, 0, 0], scale = 1, kind, kind2, mix = 0, glow = 0, T, w = 2.2 }) => {
  const h = w * 760 / 1100;
  return (
    <group position={position} rotation={rotation} scale={scale}>
      {glow > 0.01 && <>
        <mesh position={[0, 0, -0.05]} scale={[1 + Math.sin(T * 5) * 0.03, 1, 1]}><planeGeometry args={[w * 2.1, w * 1.7]} /><meshBasicMaterial map={glowTexture()} color="#ffd86a" transparent opacity={0.75 * glow} blending={THREE.AdditiveBlending} depthWrite={false} /></mesh>
        <mesh position={[0, 0, -0.04]}><planeGeometry args={[w * 1.5, w * 1.2]} /><meshBasicMaterial map={glowTexture()} color="#9fe3ff" transparent opacity={0.5 * glow} blending={THREE.AdditiveBlending} depthWrite={false} /></mesh>
      </>}
      <mesh><boxGeometry args={[w + 0.08, h + 0.08, 0.03]} /><Toon color="#a9743a" /></mesh>
      <mesh position={[0, 0, 0.02]}><planeGeometry args={[w, h]} /><meshBasicMaterial map={makeMap(kind)} toneMapped={false} /></mesh>
      {kind2 && mix > 0.001 && <mesh position={[0, 0, 0.022]}><planeGeometry args={[w, h]} /><meshBasicMaterial map={makeMap(kind2)} transparent opacity={mix} toneMapped={false} /></mesh>}
    </group>
  );
};

/* ---------- Havo shari, bulutlar, tog'lar ---------- */
let balloonTex: THREE.CanvasTexture | null = null;
const makeBalloon = () => {
  if (balloonTex) return balloonTex;
  const c = document.createElement('canvas'); c.width = 512; c.height = 256; const g = c.getContext('2d')!;
  const cols = ['#ff4d5e', '#ffd23f', '#3ec6e0', '#ffffff', '#7bd65b', '#ff8a3d', '#a56bff', '#ffffff'];
  cols.forEach((col, i) => { g.fillStyle = col; g.fillRect(i * 64, 0, 64, 256); });
  g.fillStyle = 'rgba(255,255,255,0.7)'; g.fillRect(0, 118, 512, 22); g.fillStyle = 'rgba(0,0,0,0.12)'; g.fillRect(0, 130, 512, 8);
  balloonTex = new THREE.CanvasTexture(c); balloonTex.colorSpace = THREE.SRGBColorSpace; balloonTex.wrapS = THREE.RepeatWrapping; return balloonTex;
};
export const Balloon: React.FC<{ position: V3; rotation?: V3; scale?: number; T: number; burner?: number }> = ({ position, rotation = [0, 0, 0], scale = 1, T, burner = 0 }) => (
  <group position={position} rotation={rotation} scale={scale}>
    <group position={[0, 0, 0]} rotation={[0, T * 0.15, 0]}>
      <mesh position={[0, 4.1, 0]} scale={[1, 1.15, 1]}><sphereGeometry args={[2.1, 40, 28]} /><meshToonMaterial map={makeBalloon()} gradientMap={undefined} /></mesh>
      <mesh position={[0, 2.0, 0]}><cylinderGeometry args={[0.95, 0.55, 0.9, 24, 1, true]} /><meshToonMaterial map={makeBalloon()} side={THREE.DoubleSide} /></mesh>
    </group>
    {/* arqonlar */}
    {[[-0.55, -0.55], [0.55, -0.55], [-0.55, 0.55], [0.55, 0.55]].map(([x, z], i) => (
      <mesh key={i} position={[x * 1.05, 1.0, z * 1.05]} rotation={[z * 0.03, 0, -x * 0.12]}><cylinderGeometry args={[0.018, 0.018, 2.4, 5]} /><meshBasicMaterial color="#5a3a1a" /></mesh>
    ))}
    {/* savat */}
    <group position={[0, -0.3, 0]}>
      <mesh><boxGeometry args={[1.5, 0.9, 1.5]} /><Toon color="#c98f4a" /></mesh>
      {[-0.6, -0.2, 0.2, 0.6].map((y, i) => <mesh key={i} position={[0, y * 0.5 - 0.0, 0.76]}><boxGeometry args={[1.52, 0.05, 0.03]} /><Toon color="#8a5a28" /></mesh>)}
      <mesh position={[0, 0.5, 0]}><boxGeometry args={[1.62, 0.1, 1.62]} /><Toon color="#8a5a28" /></mesh>
    </group>
    {/* gorelka */}
    <mesh position={[0, 1.95, 0]}><cylinderGeometry args={[0.18, 0.28, 0.35, 12]} /><Toon color="#555a68" /></mesh>
    {burner > 0.01 && <group position={[0, 2.25, 0]}>
      <mesh position={[0, 0.3 * burner, 0]}><coneGeometry args={[0.2, 0.9 * burner, 10]} /><meshBasicMaterial color="#ff9a2a" transparent opacity={0.9} /></mesh>
      <mesh position={[0, 0.2 * burner, 0]}><coneGeometry args={[0.1, 0.55 * burner, 8]} /><meshBasicMaterial color="#fff0a0" /></mesh>
    </group>}
  </group>
);
export const Cloud: React.FC<{ position: V3; s?: number; o?: number }> = ({ position, s = 1, o = 1 }) => (
  <group position={position} scale={s}>
    {[[0, 0, 0, 1.2], [1.1, -0.1, 0.1, 0.95], [-1.1, -0.1, 0, 0.9], [0.5, 0.55, 0, 0.85], [-0.5, 0.45, 0.1, 0.8], [1.9, -0.3, 0, 0.6], [-1.8, -0.3, 0, 0.6]].map(([x, y, z, r], i) => (
      <mesh key={i} position={[x, y, z]} scale={[1, 0.8, 0.9]}><sphereGeometry args={[r, 18, 14]} /><meshBasicMaterial color="#ffffff" transparent opacity={0.96 * o} fog={false} /></mesh>
    ))}
    <mesh position={[0, -0.55, 0]} scale={[3.4, 0.2, 1.5]}><sphereGeometry args={[1, 12, 8]} /><meshBasicMaterial color="#dbe9ff" transparent opacity={0.8 * o} fog={false} /></mesh>
  </group>
);
export const Mountain: React.FC<{ position: V3; h?: number; w?: number; color?: string; snow?: boolean }> = ({ position, h = 10, w = 8, color = '#7d8fb3', snow = true }) => (
  <group position={position}>
    <mesh position={[0, h / 2, 0]}><coneGeometry args={[w, h, 6]} /><Toon color={color} /></mesh>
    {snow && <mesh position={[0, h * 0.82, 0]}><coneGeometry args={[w * 0.36, h * 0.36, 6]} /><Toon color="#ffffff" /></mesh>}
  </group>
);

/* ---------- Parij ---------- */
const Beam: React.FC<{ a: V3; b: V3; w?: number; color?: string }> = ({ a, b, w = 0.22, color = '#6a5750' }) => {
  const va = new THREE.Vector3(...a), vb = new THREE.Vector3(...b); const d = vb.clone().sub(va); const len = d.length();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize());
  const m = va.clone().add(vb).multiplyScalar(0.5);
  return <mesh position={m.toArray() as V3} quaternion={q}><boxGeometry args={[w, len, w]} /><meshToonMaterial color={color} /></mesh>;
};
/** Eyfel minorasi: burchak ustunlari + X-bog'lamlar (panjarali temir ko'rinish) */
export const Eiffel: React.FC<{ position: V3; s?: number }> = ({ position, s = 1 }) => {
  const IRON = '#6a5750', IRON2 = '#4d3f3a';
  // balandlik -> yarim kenglik
  const prof: [number, number][] = [[0, 7.2], [4.5, 4.1], [9, 2.6], [13, 1.8], [20, 1.15], [27, 0.7], [34, 0.28]];
  const rAt = (y: number) => { for (let k = 0; k < prof.length - 1; k++) { const [y0, r0] = prof[k], [y1, r1] = prof[k + 1]; if (y <= y1) return r0 + (r1 - r0) * ((y - y0) / (y1 - y0)); } return 0.2; };
  const levels = [0, 4.5, 9, 13, 20, 27, 34];
  const els: React.ReactNode[] = [];
  let key = 0;
  const C = (sx: number, sz: number, y: number): V3 => [sx * rAt(y), y, sz * rAt(y)];
  for (const [sx, sz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]] as const) {
    for (let k = 0; k < levels.length - 1; k++) els.push(<Beam key={key++} a={C(sx, sz, levels[k])} b={C(sx, sz, levels[k + 1])} w={k < 2 ? 0.55 : k < 4 ? 0.34 : 0.2} color={IRON} />);
  }
  for (let k = 0; k < levels.length - 1; k++) {
    const y0 = levels[k], y1 = levels[k + 1];
    for (const [ax, az, bx, bz] of [[1, 1, -1, 1], [-1, 1, -1, -1], [-1, -1, 1, -1], [1, -1, 1, 1]] as const) {
      els.push(<Beam key={key++} a={C(ax, az, y0)} b={C(bx, bz, y1)} w={0.12} color={IRON2} />);
      els.push(<Beam key={key++} a={C(bx, bz, y0)} b={C(ax, az, y1)} w={0.12} color={IRON2} />);
      els.push(<Beam key={key++} a={C(ax, az, y1)} b={C(bx, bz, y1)} w={0.2} color={IRON2} />);
    }
  }
  return (
    <group position={position} scale={s}>
      {els}
      <mesh position={[0, 9, 0]}><boxGeometry args={[rAt(9) * 2 + 1.0, 0.7, rAt(9) * 2 + 1.0]} /><meshToonMaterial color={IRON2} /></mesh>
      <mesh position={[0, 20, 0]}><boxGeometry args={[rAt(20) * 2 + 0.8, 0.5, rAt(20) * 2 + 0.8]} /><meshToonMaterial color={IRON2} /></mesh>
      {/* pastki kamar */}
      {[0, 1, 2, 3].map((k) => <mesh key={k} position={[Math.cos(k * 1.571) * 0.0, 2.4, 0]} rotation={[0, k * 1.571, 0]}><torusGeometry args={[4.1, 0.28, 8, 24, Math.PI]} /><meshToonMaterial color={IRON} /></mesh>)}
      <mesh position={[0, 35.5, 0]}><cylinderGeometry args={[0.03, 0.14, 4, 6]} /><meshToonMaterial color={IRON2} /></mesh>
      <mesh position={[0, 37.6, 0]}><sphereGeometry args={[0.2, 8, 6]} /><meshBasicMaterial color="#ffe27a" /></mesh>
    </group>
  );
};
export const Building: React.FC<{ position: V3; w?: number; h?: number; d?: number; color?: string; roof?: string; ry?: number }> = ({ position, w = 3, h = 5, d = 3, color = '#f1e3c4', roof = '#4a5568', ry = 0 }) => (
  <group position={position} rotation={[0, ry, 0]}>
    <mesh position={[0, h / 2, 0]}><boxGeometry args={[w, h, d]} /><Toon color={color} /></mesh>
    <mesh position={[0, h + 0.5, 0]}><boxGeometry args={[w * 1.04, 1.0, d * 1.04]} /><Toon color={roof} /></mesh>
    <mesh position={[0, h + 1.15, 0]}><boxGeometry args={[w * 0.8, 0.5, d * 0.8]} /><Toon color={roof} /></mesh>
    {Array.from({ length: Math.max(1, Math.floor(h / 1.6)) }, (_, r) => [-0.3, 0.3].map((u, c) => (
      <group key={`${r}${c}`} position={[u * w, 1.1 + r * 1.5, d / 2 + 0.02]}>
        <mesh><boxGeometry args={[0.55, 0.9, 0.05]} /><meshToonMaterial color="#8fb7d9" emissive="#3b5f86" emissiveIntensity={0.25} /></mesh>
        <mesh position={[0, -0.5, 0.05]}><boxGeometry args={[0.72, 0.08, 0.14]} /><Toon color="#2d2d38" /></mesh>
      </group>)))}
    <mesh position={[0, 0.5, d / 2 + 0.02]}><boxGeometry args={[0.8, 1.0, 0.05]} /><Toon color="#6b3b2a" /></mesh>
  </group>
);
export const Tree: React.FC<{ position: V3; s?: number; color?: string }> = ({ position, s = 1, color = '#6bb85a' }) => (
  <group position={position} scale={s}>
    <mesh position={[0, 0.9, 0]}><cylinderGeometry args={[0.12, 0.16, 1.8, 8]} /><Toon color="#7a4a2a" /></mesh>
    <Blob r={0.95} color={color} p={[0, 2.3, 0]} o={0} /><Blob r={0.6} color={color} p={[0.5, 1.8, 0.2]} o={0} />
  </group>
);
export const Lamp: React.FC<{ position: V3; on?: number }> = ({ position, on = 1 }) => (
  <group position={position}>
    <mesh position={[0, 1.4, 0]}><cylinderGeometry args={[0.06, 0.09, 2.8, 8]} /><Toon color="#2f3a4a" /></mesh>
    <mesh position={[0, 2.95, 0]}><sphereGeometry args={[0.25, 12, 10]} /><meshBasicMaterial color={on > 0.5 ? '#ffe9a8' : '#cfd6e0'} /></mesh>
  </group>
);
export const Cafe: React.FC<{ position: V3 }> = ({ position }) => (
  <group position={position}>
    <mesh position={[0, 0.7, 0]}><cylinderGeometry args={[0.5, 0.5, 0.06, 16]} /><Toon color="#fff7ea" /></mesh>
    <mesh position={[0, 0.35, 0]}><cylinderGeometry args={[0.05, 0.05, 0.7, 6]} /><Toon color="#2f3a4a" /></mesh>
    {[0, 2.1, 4.2].map((a, i) => <mesh key={i} position={[Math.cos(a) * 0.75, 0.38, Math.sin(a) * 0.75]}><cylinderGeometry args={[0.2, 0.2, 0.06, 10]} /><Toon color="#d94f4f" /></mesh>)}
    <mesh position={[0, 1.7, 0]}><coneGeometry args={[1.1, 0.5, 12]} /><Toon color="#ff6b6b" /></mesh>
    <mesh position={[0, 1.0, 0]}><cylinderGeometry args={[0.03, 0.03, 1.4, 6]} /><Toon color="#d9d9e3" /></mesh>
  </group>
);
export const Plaza: React.FC<{ r?: number }> = ({ r = 14 }) => (
  <group>
    <mesh rotation={[-Math.PI / 2, 0, 0]}><circleGeometry args={[r * 5, 64]} /><Toon color="#8cc07a" /></mesh>
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]}><circleGeometry args={[r, 64]} /><Toon color="#d8cfc4" /></mesh>
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.03, 0]}><ringGeometry args={[r * 0.55, r * 0.58, 64]} /><Toon color="#bfb4a6" /></mesh>
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.03, 0]}><ringGeometry args={[r * 0.25, r * 0.27, 64]} /><Toon color="#bfb4a6" /></mesh>
  </group>
);
export const Pyramid: React.FC<{ position: V3; s?: number; color?: string; opacity?: number }> = ({ position, s = 1, color = '#f1c35a', opacity = 1 }) => (
  <group position={position} scale={s}>
    <mesh rotation={[0, Math.PI / 4, 0]}><coneGeometry args={[1, 1.2, 4]} /><meshToonMaterial color={color} transparent opacity={opacity} /></mesh>
    <mesh position={[1.1, -0.2, 0.3]} rotation={[0, Math.PI / 4, 0]} scale={0.6}><coneGeometry args={[1, 1.2, 4]} /><meshToonMaterial color="#e6b04a" transparent opacity={opacity} /></mesh>
  </group>
);
export const FlowerPot: React.FC<{ position: V3; color?: string }> = ({ position, color = '#ff6b9a' }) => (
  <group position={position}>
    <mesh position={[0, 0.2, 0]}><cylinderGeometry args={[0.28, 0.2, 0.4, 10]} /><Toon color="#c9744a" /></mesh>
    {[0, 1.3, 2.6, 3.9, 5.2].map((a, i) => <Blob key={i} r={0.12} color={i % 2 ? color : '#ffd23f'} p={[Math.cos(a) * 0.14, 0.5 + (i % 2) * 0.08, Math.sin(a) * 0.14]} o={0} />)}
  </group>
);
export { Blob, Caps, Toon, OUT };
