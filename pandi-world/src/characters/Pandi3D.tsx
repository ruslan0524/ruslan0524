import React from 'react';
import { useCurrentFrame } from 'remotion';
import { Blob, Caps, Toon, OUT } from '../lib/mat';
import type { V3 } from '../lib/anim';

export type Mouth = 'smile' | 'grin' | 'o' | 'talk';
export type PandiProps = {
  position?: V3; rotation?: V3; scale?: number; mouth?: Mouth;
  eyes?: 'open' | 'closed'; wave?: number; armR?: number; armL?: number; brow?: number;
  look?: [number, number]; tilt?: number; bob?: number; seed?: number; legs?: number; flap?: number; backpack?: boolean; crouch?: number;
};
/** PANDI: doimiy dizayn. Hech qaysi sahnada o'zgartirmang (characters/pandi.json bilan mos). */
export const WHITE = '#fbfaf8', BLACK = '#2a2530', RED = '#e8252e', RED_D = '#b81822', GOLD = '#ffc83d';

export const Pandi3D: React.FC<PandiProps> = ({
  position = [0, 0, 0], rotation = [0, 0, 0], scale = 1, mouth = 'smile', eyes = 'open', wave = 0, armR = 0.3, armL = 0.3,
  brow = 0.3, look = [0, 0], tilt = 0, bob = 0, seed = 0, legs = 0, flap = 0, backpack = true, crouch = 0,
}) => {
  const f = useCurrentFrame();
  const blink = eyes === 'closed' ? 0.06 : (f + seed * 41) % 100 < 4 ? 0.1 : 1;
  const breathe = Math.sin(f * 0.09 + seed) * 0.012;
  const yb = Math.sin(f * 0.07 + seed) * 0.05 * bob;
  const thR = wave * (2.5 + Math.sin(f * 0.5) * 0.45) + (1 - wave) * (armR + Math.sin(f * 0.07 + seed) * 0.05);
  const thL = -(armL + Math.cos(f * 0.06 + seed) * 0.05);
  const open = 0.35 + Math.abs(Math.sin(f * 0.55)) * 0.75;
  const kick = Math.sin(f * 0.4) * legs;
  const sq = 1 - crouch * 0.12;

  const Eye: React.FC<{ x: number }> = ({ x }) => (
    <group position={[x, 1.58, 0.67]} scale={[1, blink, 1]}>
      <Blob r={0.135} color="#ffffff" o={0} p={[0, 0, 0.07]} s={[1, 1.1, 0.55]} />
      <Blob r={0.095} color="#120d18" o={0} p={[look[0] * 0.035, look[1] * 0.035, 0.12]} s={[1, 1.1, 0.5]} />
      <Blob r={0.032} color="#ffffff" o={0} p={[look[0] * 0.035 + 0.03, look[1] * 0.035 + 0.045, 0.16]} />
      <Blob r={0.016} color="#ffffff" o={0} p={[look[0] * 0.035 - 0.03, look[1] * 0.035 - 0.03, 0.155]} />
    </group>
  );

  return (
    <group position={position} rotation={rotation} scale={scale}>
      <group position={[0, yb, 0]} scale={[1, sq, 1]}>
        {/* oyoqlar */}
        <Caps r={0.24} len={0.22} color={BLACK} p={[-0.34, 0.26 + kick * 0.08, 0.12]} rot={[kick * 0.5, 0, 0.08]} />
        <Caps r={0.24} len={0.22} color={BLACK} p={[0.34, 0.26 - kick * 0.08, 0.12]} rot={[-kick * 0.5, 0, -0.08]} />
        {/* tana */}
        <Blob r={0.66} color={WHITE} p={[0, 0.78 + breathe, 0]} s={[1, 1.02, 0.92]} />
        {/* yelka bandi (qora) */}
        <mesh position={[0, 1.02, 0]} rotation={[Math.PI / 2, 0, 0]}><torusGeometry args={[0.6, 0.15, 12, 32]} /><Toon color={BLACK} /></mesh>
        {/* qo'llar */}
        <group position={[0.66, 1.1, 0]} rotation={[0, 0, thR]}><Caps r={0.19} len={0.36} color={BLACK} p={[0, -0.32, 0]} /></group>
        <group position={[-0.66, 1.1, 0]} rotation={[0, 0, thL]}><Caps r={0.19} len={0.36} color={BLACK} p={[0, -0.32, 0]} /></group>
        {/* ryukzak (qizil) */}
        {backpack && (
          <group>
            <group position={[0, 0.95, -0.66]}>
              <Blob r={0.5} color={RED} s={[0.95, 1.08, 0.55]} o={0.035} />
              <group position={[0, 0.34, 0]} rotation={[-flap * 1.1, 0, 0]}>
                <Blob r={0.42} color={RED_D} p={[0, 0.02, 0.04]} s={[1.1, 0.5, 0.62]} o={0.03} />
              </group>
              <Blob r={0.26} color={RED_D} p={[0, -0.18, -0.2]} s={[1.1, 0.8, 0.5]} o={0.03} />
              <mesh position={[0, 0.3, -0.31]}><boxGeometry args={[0.1, 0.1, 0.05]} /><meshToonMaterial color={GOLD} /></mesh>
            </group>
            {/* yelka tasmalari (old tomondan ko'rinadi) */}
            <Caps r={0.055} len={0.55} color={RED} p={[-0.34, 0.95, 0.52]} rot={[0.1, 0, 0.1]} o={0.02} />
            <Caps r={0.055} len={0.55} color={RED} p={[0.34, 0.95, 0.52]} rot={[0.1, 0, -0.1]} o={0.02} />
            <mesh position={[0, 0.78, 0.6]}><boxGeometry args={[0.7, 0.05, 0.04]} /><meshToonMaterial color={RED_D} /></mesh>
            <mesh position={[0, 0.78, 0.63]}><boxGeometry args={[0.1, 0.09, 0.03]} /><meshToonMaterial color={GOLD} /></mesh>
          </group>
        )}
        {/* bosh */}
        <group position={[0, 0, 0]} rotation={[0, 0, tilt]}>
          <Blob r={0.84} color={WHITE} p={[0, 1.62, 0]} s={[1.14, 1, 1]} />
          {/* yonoq tuklari */}
          <Blob r={0.2} color={WHITE} p={[-0.9, 1.45, 0.18]} s={[0.9, 1, 0.9]} o={0.03} />
          <Blob r={0.2} color={WHITE} p={[0.9, 1.45, 0.18]} s={[0.9, 1, 0.9]} o={0.03} />
          <Blob r={0.1} color={WHITE} p={[0, 2.45, 0.08]} s={[0.8, 1.2, 0.8]} o={0.025} rot={[0, 0, 0.3]} />
          {/* quloqlar */}
          <Blob r={0.27} color={BLACK} p={[-0.7, 2.28, -0.05]} />
          <Blob r={0.27} color={BLACK} p={[0.7, 2.28, -0.05]} />
          <Blob r={0.15} color="#5a4a62" o={0} p={[-0.7, 2.28, 0.1]} s={[0.8, 0.8, 0.5]} />
          <Blob r={0.15} color="#5a4a62" o={0} p={[0.7, 2.28, 0.1]} s={[0.8, 0.8, 0.5]} />
          {/* ko'z dog'lari */}
          <Blob r={0.24} color={BLACK} o={0} p={[-0.37, 1.58, 0.66]} s={[0.95, 1.3, 0.5]} rot={[0, 0, 0.5]} />
          <Blob r={0.24} color={BLACK} o={0} p={[0.37, 1.58, 0.66]} s={[0.95, 1.3, 0.5]} rot={[0, 0, -0.5]} />
          <Eye x={-0.37} /><Eye x={0.37} />
          {/* qoshlar */}
          <Caps r={0.022} len={0.13} color={BLACK} o={0} p={[-0.37, 1.95 + brow * 0.07, 0.7]} rot={[0, 0, Math.PI / 2 + 0.15 + brow * 0.3]} />
          <Caps r={0.022} len={0.13} color={BLACK} o={0} p={[0.37, 1.95 + brow * 0.07, 0.7]} rot={[0, 0, Math.PI / 2 - 0.15 - brow * 0.3]} />
          {/* burun, yonoq, og'iz */}
          <Blob r={0.09} color={BLACK} o={0} p={[0, 1.34, 0.82]} s={[1.35, 0.9, 0.9]} />
          <Blob r={0.1} color="#ff9fb7" o={0} p={[-0.62, 1.3, 0.56]} s={[1.2, 0.75, 0.4]} />
          <Blob r={0.1} color="#ff9fb7" o={0} p={[0.62, 1.3, 0.56]} s={[1.2, 0.75, 0.4]} />
          {mouth === 'smile' && <mesh position={[0, 1.27, 0.8]} rotation={[0, 0, Math.PI]}><torusGeometry args={[0.1, 0.02, 8, 20, Math.PI]} /><meshBasicMaterial color={OUT} /></mesh>}
          {mouth === 'grin' && (<group position={[0, 1.24, 0.8]}><Blob r={0.12} color="#3a1020" o={0} s={[1.5, 0.75, 0.5]} /><Blob r={0.06} color="#ff7b93" o={0} p={[0, -0.04, 0.02]} s={[1.5, 0.6, 0.4]} /></group>)}
          {mouth === 'o' && (<group position={[0, 1.2, 0.8]}><Blob r={0.085} color="#3a1020" o={0} s={[1, 1.3, 0.5]} /><Blob r={0.045} color="#ff7b93" o={0} p={[0, -0.03, 0.02]} s={[1.2, 0.7, 0.4]} /></group>)}
          {mouth === 'talk' && (<group position={[0, 1.22, 0.8]}><Blob r={0.095} color="#3a1020" o={0} s={[1.3, open, 0.5]} /><Blob r={0.05} color="#ff7b93" o={0} p={[0, -0.03 * open, 0.02]} s={[1.3, 0.6 * open, 0.4]} /></group>)}
        </group>
      </group>
    </group>
  );
};

/** Kichkina tulki: to'q sariq, oq dum uchi, ko'k sharf (characters/fox.json) */
export const Fox: React.FC<{ position?: V3; rotation?: V3; scale?: number; talk?: boolean; walk?: number; seed?: number; look?: [number, number]; wag?: number }> = ({
  position = [0, 0, 0], rotation = [0, 0, 0], scale = 1, talk = false, walk = 0, seed = 0, look = [0, 0], wag = 1,
}) => {
  const f = useCurrentFrame();
  const OR = '#ff8a2b', CREAM = '#fff3e0', DK = '#3a2a2e', BLUE = '#3a78d8';
  const hop = Math.abs(Math.sin(f * 0.42)) * 0.1 * walk;
  const tail = Math.sin(f * 0.25 + seed) * 0.35 * wag;
  const open = talk ? 0.3 + Math.abs(Math.sin(f * 0.6)) * 0.7 : 0;
  const blink = (f + seed * 29) % 110 < 4 ? 0.1 : 1;
  const Eye: React.FC<{ x: number }> = ({ x }) => (
    <group position={[x, 0.95, 0.5]} scale={[1, blink, 1]}>
      <Blob r={0.095} color="#ffffff" o={0} s={[1, 1.1, 0.5]} />
      <Blob r={0.068} color="#1a1118" o={0} p={[look[0] * 0.025, look[1] * 0.025, 0.05]} s={[1, 1.1, 0.5]} />
      <Blob r={0.024} color="#fff" o={0} p={[look[0] * 0.025 + 0.02, look[1] * 0.025 + 0.03, 0.09]} />
    </group>
  );
  return (
    <group position={position} rotation={rotation} scale={scale}>
      <group position={[0, hop, 0]}>
        {/* dum */}
        <group position={[-0.1, 0.45, -0.45]} rotation={[0.6, tail, 0.3]}>
          <Caps r={0.2} len={0.6} color={OR} p={[0, 0.25, 0]} />
          <Blob r={0.22} color={CREAM} p={[0, 0.72, 0]} s={[0.95, 1.1, 0.95]} />
        </group>
        <Caps r={0.15} len={0.14} color={DK} p={[-0.18, 0.2, 0.15 + Math.sin(f * 0.42) * 0.08 * walk]} />
        <Caps r={0.15} len={0.14} color={DK} p={[0.18, 0.2, 0.15 - Math.sin(f * 0.42) * 0.08 * walk]} />
        <Blob r={0.4} color={OR} p={[0, 0.58, 0]} s={[0.95, 1, 1.1]} />
        <Blob r={0.26} color={CREAM} p={[0, 0.5, 0.25]} s={[0.9, 1, 0.6]} o={0} />
        {/* sharf */}
        <mesh position={[0, 0.92, 0.02]} rotation={[Math.PI / 2, 0, 0]}><torusGeometry args={[0.3, 0.075, 10, 24]} /><Toon color={BLUE} /></mesh>
        <Blob r={0.09} color={BLUE} p={[0.16, 0.78, 0.3]} s={[0.8, 1.5, 0.6]} o={0.02} rot={[0, 0, -0.25]} />
        {/* bosh */}
        <Blob r={0.46} color={OR} p={[0, 1.15, 0.05]} s={[1.18, 0.92, 1]} />
        <Blob r={0.3} color={CREAM} p={[0, 1.02, 0.3]} s={[1.1, 0.7, 0.7]} o={0} />
        <mesh position={[-0.28, 1.62, 0]} rotation={[0, 0, 0.25]}><coneGeometry args={[0.16, 0.38, 4]} /><Toon color={OR} /></mesh>
        <mesh position={[0.28, 1.62, 0]} rotation={[0, 0, -0.25]}><coneGeometry args={[0.16, 0.38, 4]} /><Toon color={OR} /></mesh>
        <mesh position={[-0.3, 1.76, 0.0]} rotation={[0, 0, 0.25]}><coneGeometry args={[0.07, 0.14, 4]} /><Toon color={DK} /></mesh>
        <mesh position={[0.3, 1.76, 0.0]} rotation={[0, 0, -0.25]}><coneGeometry args={[0.07, 0.14, 4]} /><Toon color={DK} /></mesh>
        <Eye x={-0.2} /><Eye x={0.2} />
        <Blob r={0.055} color={DK} o={0} p={[0, 1.03, 0.62]} s={[1.3, 0.9, 0.9]} />
        <Blob r={0.07} color="#ff9fb7" o={0} p={[-0.34, 0.97, 0.45]} s={[1.2, 0.7, 0.4]} />
        <Blob r={0.07} color="#ff9fb7" o={0} p={[0.34, 0.97, 0.45]} s={[1.2, 0.7, 0.4]} />
        {talk ? <Blob r={0.06} color="#3a1020" o={0} p={[0, 0.9, 0.6]} s={[1.2, 0.5 + open, 0.5]} /> : <mesh position={[0, 0.94, 0.6]} rotation={[0, 0, Math.PI]}><torusGeometry args={[0.06, 0.014, 8, 16, Math.PI]} /><meshBasicMaterial color={OUT} /></mesh>}
      </group>
    </group>
  );
};
