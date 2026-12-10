import React, { useMemo } from 'react';
import { Stars } from '@react-three/drei';
import { SpacePanda3D } from '../characters/SpacePanda3D';
import { Saturn, Asteroid } from './props';
import { Rig } from './Rig';
import { SceneProps, seg, ease, rng } from '../lib/anim';
import cues from '../lib/cues.json';

const wrap = (x: number, span: number) => ((x % span) + span) % span - span / 2;

export const Scene2: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const D = portrait ? 1.7 : 1;
  const V = 9; // dunyo tezligi
  const bg = useMemo(() => { const r = rng(21); return Array.from({ length: 16 }, () => ({ x: r() * 50, y: (r() - 0.5) * 7, z: -2 - r() * 9, s: 0.4 + r() * 0.9, par: 0.5 + r() * 0.5, seed: Math.floor(r() * 4) })); }, []);
  const streaks = useMemo(() => { const r = rng(4); return Array.from({ length: 22 }, () => ({ x: r() * 40, y: (r() - 0.5) * 8, z: -1 - r() * 5, len: 1.5 + r() * 2.5 })); }, []);
  const dodgeT = cues.dodges.map((d) => d - 8);
  // panda y: tosh yo'lidan egilish (yuqori, past, yuqori)
  const dir = [1, -1, 1];
  let py = Math.sin(t * 1.3) * 0.12, roll = 0;
  dodgeT.forEach((tt, i) => {
    const u = seg(t, tt - 0.9, tt + 0.6);
    const bump = Math.sin(Math.PI * ease(u));
    py += dir[i] * 1.7 * bump; roll += dir[i] * -6.28 * (u > 0 && u < 1 ? ease(u) : 0) * (i === 1 ? 1 : 0);
  });
  const near = dodgeT.some((tt) => t > tt - 1 && t < tt + 0.3);
  const lean = -0.75 + Math.sin(t * 2) * 0.05;
  return (
    <group>
      <color attach="background" args={['#050816']} />
      <Rig pos={[Math.sin(t * 0.7) * 0.35, 0.9 + Math.sin(t * 0.5) * 0.25, 9.6 * D]} look={[0.3, 0.5, 0]} roll={Math.sin(t * 0.6) * 0.03} />
      <ambientLight intensity={0.9} />
      <directionalLight position={[-4, 5, 6]} intensity={2.3} color="#fff0e0" />
      <directionalLight position={[5, -2, 3]} intensity={0.8} color="#7aa8ff" />
      <Stars radius={90} depth={50} count={3500} factor={6} saturation={0} fade />
      <Saturn position={portrait ? [4.2 - t * 0.08, 7.6, -20] : [15.5 - t * 0.1, 3.4, -20]} r={portrait ? 2.6 : 2.2} />
      {/* tezlik chiziqlari */}
      {streaks.map((s, i) => (
        <mesh key={i} position={[wrap(s.x - t * V * 1.3, 40), s.y, s.z]} rotation={[0, 0, Math.PI / 2]}><capsuleGeometry args={[0.012, s.len, 3, 6]} /><meshBasicMaterial color="#a8c4ff" transparent opacity={0.45} /></mesh>
      ))}
      {bg.map((a, i) => <Asteroid key={i} position={[wrap(a.x - t * V * a.par, 50), a.y, a.z]} s={a.s} spin={t * (0.5 + a.par) + i} seed={a.seed} />)}
      {/* asosiy toshlar: panda yo'lida */}
      {dodgeT.map((tt, i) => <Asteroid key={'h' + i} position={[(tt - t) * V, 0.1, 0.2]} s={1.6 + i * 0.2} spin={t * 1.6 + i} seed={i + 1} />)}
      <group rotation={[0, 0, lean]}>
        <group rotation={[roll, 0, 0]}>
          <SpacePanda3D
            position={[0, py, 0]} rotation={[0, 0.45, 0]} flame={1} floatAmt={1} seed={2}
            mouth={near ? 'o' : t > 5 ? 'talk' : 'smile'} brow={near ? 1 : 0.5} armR={1.9} armL={1.5} look={[1, 0]} legs={0.6}
          />
        </group>
      </group>
    </group>
  );
};
