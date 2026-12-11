import React from 'react';
import { Pandi3D, Fox } from '../../characters/Pandi3D';
import { Shadow, MapSheet, Pyramid, Sparkles, SkyDome, Sun, Cloud } from '../props';
import { ParisSet } from '../Paris';
import { Rig } from '../Rig';
import { Bunting, Platform, SeineCity } from './sets';
import { SceneProps, seg, ease, easeOut, lerp, V3, clamp } from '../../lib/anim';
import { useEp } from '../../EpisodeContext';

/** Kamera biroz pastga qaraydi: qahramonlar kadrda yuqoriroq turadi, pastki yozuv ularni to'smaydi */
const LRig: React.FC<React.ComponentProps<typeof Rig> & { portrait: boolean }> = ({ portrait, look, ...r }) => <Rig {...r} look={[look[0], look[1] - (portrait ? 0.9 : 0.3), look[2]]} />;
const mixV = (a: V3, b: V3, k: number): V3 => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)];
const flutter = (t: number, k = 1): V3 => [Math.sin(t * 9) * 0.5 * k, Math.sin(t * 6) * 0.7 * k, Math.sin(t * 7.5) * 0.4 * k];
const DayLight: React.FC<{ warm?: string }> = ({ warm = '#ffd9a8' }) => (<>
  <hemisphereLight args={['#ffe7c8', '#9fb88a', 0.95]} />
  <directionalLight position={[-8, 8, 8]} intensity={2.1} color={warm} />
  <directionalLight position={[8, 4, 4]} intensity={0.45} color="#a8c8ff" />
</>);

/* ===== SAHNA 1 (0-7 s): HOOK — uchib yurgan xarita ===== */
export const E1S1: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const { speaking } = useEp();
  const D = portrait ? 1.75 : 1.0;
  const hover = (tt: number): V3 => [-0.8 + Math.sin(tt * 1.7) * 1.6, 4.0 + Math.sin(tt * 2.3) * 0.5, 1.0 + Math.cos(tt * 1.7) * 0.8];
  const u = seg(t, 0, 1.8);
  const start: V3 = [lerp(3.4, -1.4, u) + Math.sin(u * 9) * 0.6, lerp(3.4, 4.2, u) + Math.sin(u * 7) * 0.5, lerp(8.5 * D, 1.0, easeOut(u))];
  let mp = mixV(start, hover(t), ease(seg(t, 0.9, 1.8)));
  const flee: V3 = [-2 - (t - 4.4) * 3.2, 3.5 + Math.sin(t * 5) * 0.6, 0.5 - (t - 4.4) * 1.2];
  mp = mixV(mp, flee, ease(seg(t, 4.4, 5.4)));
  const run = ease(seg(t, 4.4, 6.8));
  const px = lerp(0.8, -2.1, run);
  const hop = t > 4.4 && t < 6.9 ? Math.abs(Math.sin(t * 9)) * 0.25 : 0;
  const talk = speaking(T, 'pandi');
  const look: [number, number] = [clamp((mp[0] - px) * 0.5, -1, 1), clamp((mp[1] - 2.2) * 0.4, -1, 1)];
  return (
    <group>
      <color attach="background" args={['#ffd9b0']} />
      <fog attach="fog" args={['#ffe2c0', 40, 120]} />
      <ParisSet />
      <LRig portrait={portrait} pos={[lerp(0, -0.6, run), 2.2, 9.2 * D]} look={[lerp(0, -0.8, run), 1.9, 0]} roll={Math.sin(t * 0.7) * 0.01 + (t < 1.2 ? (1.2 - t) * 0.04 : 0)} />
      <DayLight />
      <Shadow position={[px, 0, 0.5]} r={0.95} o={0.3} />
      <Pandi3D position={[px, hop, 0.5]} rotation={[0, run > 0 ? -0.95 : clamp((mp[0] - px) * 0.12, -0.4, 0.3), 0]} mouth={talk ? 'talk' : t < 4.4 ? 'o' : 'grin'} brow={1} look={look}
        armR={t > 4.4 ? 1.1 : 0.7} armL={t > 4.4 ? 1.1 : 0.7} legs={run > 0 && run < 1 ? 1.2 : 0} seed={1} bob={1} />
      <MapSheet position={mp} rotation={flutter(t)} scale={t < 1.2 ? 0.55 : 0.4} kind="old" T={T} />
      <Sparkles position={mp} T={T} t0={T - t + 1.3} n={10} r={1.0} dur={1.2} color="#fff3b0" />
    </group>
  );
};

/* ===== SAHNA 2 (7-21.5 s): tulki savol beradi ===== */
export const E1S2: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const { speaking } = useEp();
  const D = portrait ? 1.75 : 1.0;
  const fTalk = speaking(T, 'fox'), pTalk = speaking(T, 'pandi');
  const tilt = ease(seg(t, 0.9, 2.6)) * (1 - ease(seg(t, 4.4, 6.0)));
  const push = ease(seg(t, 0, 14));
  const laugh = t > 9.6 && t < 14.2;
  const wide = t > 6.2 && t < 8.8;
  const foxHop = laugh ? Math.abs(Math.sin(t * 9)) * 0.14 : fTalk ? Math.abs(Math.sin(t * 6)) * 0.03 : 0;
  const mapDrop = ease(seg(t, 0.2, 1.4));
  return (
    <group>
      <color attach="background" args={['#ffd9b0']} />
      <fog attach="fog" args={['#ffe2c0', 40, 120]} />
      <ParisSet />
      <LRig portrait={portrait} pos={[lerp(0.1, 0.0, push), 2.0, lerp(9.4, 7.6, push) * D]} look={[0.1, lerp(1.7, 1.8, push) + tilt * 1.6, 0]} roll={Math.sin(t * 0.5) * 0.01} />
      <DayLight />
      <Shadow position={[1.0, 0, 0.5]} r={0.95} o={0.3} /><Shadow position={[-1.15, 0, 0.6]} r={0.6} o={0.3} />
      <Pandi3D position={[1.0, 0, 0.5]} rotation={[0, -0.45, 0]} mouth={pTalk ? 'talk' : fTalk ? 'o' : 'grin'} brow={1} look={[-0.9, 0.3]} tilt={wide ? 0 : laugh ? 0.12 : 0}
        armR={wide ? 2.2 : 0.5} armL={wide ? 2.2 : 0.5} seed={2} bob={1} />
      <Fox position={[-1.15, foxHop, 0.6]} rotation={[0, 0.5, laugh ? Math.sin(t * 9) * 0.06 : 0]} talk={fTalk} look={[0.8, 0.5]} scale={1.05} seed={2} />
      <MapSheet position={[lerp(-1.15, -0.5, mapDrop), lerp(1.9, 1.05, mapDrop), lerp(1.6, 1.25, mapDrop)]} rotation={[0, 0.35, 0.12 + Math.sin(t * 2) * 0.02]} scale={lerp(0.5, 0.36, mapDrop)} kind="old" T={T} />
    </group>
  );
};

/* ===== SAHNA 3 (21.5-35 s): 1889, Butunjahon ko'rgazmasi ===== */
export const E1S3: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const { speaking } = useEp();
  const D = portrait ? 1.75 : 1.0;
  const fTalk = speaking(T, 'fox'), pTalk = speaking(T, 'pandi');
  const wx = lerp(-7, 7.0, seg(t, 0, 13.5));
  const bob = (a: number) => Math.abs(Math.sin(t * 7 + a)) * 0.06;
  return (
    <group>
      <color attach="background" args={['#bfe0ff']} />
      <fog attach="fog" args={['#e8efff', 50, 140]} />
      <ParisSet />
      <Bunting a={[-15, 6.4, -3.2]} b={[15, 6.4, -3.2]} sag={1.0} seed={3} />
      <Bunting a={[-15, 7.6, -8]} b={[15, 7.6, -8]} sag={1.3} seed={5} n={30} />
      <LRig portrait={portrait} pos={[wx - 0.4, 2.3, 9.6 * D]} look={[wx - 0.4, 1.8, 0]} roll={Math.sin(t * 0.5) * 0.008} />
      <DayLight warm="#fff0d0" />
      <Shadow position={[wx + 1.0, 0, 0.5]} r={0.95} o={0.3} /><Shadow position={[wx - 1.0, 0, 0.6]} r={0.6} o={0.3} />
      <Pandi3D position={[wx + 1.0, bob(0), 0.5]} rotation={[0, 1.1, 0]} mouth={pTalk ? 'talk' : 'o'} brow={1} look={[-1, 0.2]} legs={1.2} armR={0.6} armL={0.6} seed={3} bob={1} />
      <Fox position={[wx - 1.0, bob(1.5), 0.6]} rotation={[0, 1.0, 0]} talk={fTalk} walk={1} look={[0.9, 0.2]} scale={1.05} seed={3} />
      <Sparkles position={[wx, 3.2, 0.8]} T={T} t0={T - t + 0.9} n={16} r={2.0} dur={1.8} color="#ffe27a" />
    </group>
  );
};

/* ===== SAHNA 4 (35-47 s): Sena daryosi, shamol va xarita ===== */
export const E1S4: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const { speaking } = useEp();
  const D = portrait ? 1.75 : 1.0;
  const fTalk = speaking(T, 'fox'), pTalk = speaking(T, 'pandi');
  // Pandi: 0-5.4 turibdi; 5.4-6.4 panjaraga yuguradi; 6.4-9.6 engashadi; 9.6-10.6 tikka turadi
  const toRail = ease(seg(t, 5.4, 6.4)), back = ease(seg(t, 9.6, 10.6));
  const lean = ease(seg(t, 6.2, 7.0)) * (1 - back);
  const px = lerp(1.0, 2.3, toRail), pz = lerp(0.5, -1.7, toRail * (1 - back * 0.3));
  const jump = t > 5.4 && t < 6.0 ? Math.sin(Math.PI * seg(t, 5.4, 6.0)) * 0.5 : 0;
  const fMove = ease(seg(t, 6.2, 8.2)) * (1 - ease(seg(t, 10.4, 11.4)));
  const fx = lerp(-1.1, 1.0, fMove), fz = lerp(0.6, -1.1, fMove);
  const held: V3 = [px + 0.55, 1.05 + lean * 0.6, pz + 0.75];
  let mp: V3 = held;
  if (t >= 5.3 && t < 6.5) mp = mixV(held, [4.2, 3.6, -4.0], ease(seg(t, 5.3, 6.5)));
  else if (t >= 6.5 && t < 8.8) mp = mixV([4.2, 3.6, -4.0], [2.6, -2.0, -5.5], ease(seg(t, 6.5, 8.8)));
  else if (t >= 8.8 && t < 9.5) mp = mixV([2.6, -2.0, -5.5], [2.6, 0.9, -2.6], ease(seg(t, 8.8, 9.5)));
  else if (t >= 9.5) mp = mixV([2.6, 0.9, -2.6], [px + 0.55, 1.05, pz + 0.75], ease(seg(t, 9.5, 10.4)));
  const flying = t > 5.3 && t < 9.6;
  const shake = (t > 5.4 && t < 6.8) || (t > 8.6 && t < 9.7) ? 0.1 : 0;
  const push = ease(seg(t, 0, 12));
  return (
    <group>
      <color attach="background" args={['#bcdcff']} />
      <fog attach="fog" args={['#d6e6fb', 30, 190]} />
      <SkyDome top="#5a9cf0" mid="#a8d0f8" bottom="#e8f2ff" />
      <Sun position={[-40, 25, -120]} r={9} color="#fff4c8" />
      <Cloud position={[20, 18, -90]} s={4} o={0.7} /><Cloud position={[-28, 10, -110]} s={5} o={0.6} />
      <SeineCity />
      <Platform />
      <LRig portrait={portrait} pos={[lerp(0.2, 0.5, push) + Math.sin(T * 40) * shake, 2.2 + Math.cos(T * 37) * shake, lerp(8.6, 7.6, push) * D]} look={[0.4, lerp(-0.9, -0.4, push), 0]} roll={Math.sin(t * 0.4) * 0.008 + (shake ? Math.sin(T * 33) * 0.01 : 0)} />
      <DayLight warm="#fff0d0" />
      <Shadow position={[px, 0, pz]} r={0.95} o={0.28} />
      <Pandi3D position={[px, jump, pz]} rotation={[-lean * 0.95, lerp(-0.45, 0.2, toRail), 0]} mouth={pTalk ? 'talk' : t < 5.3 ? 'o' : lean > 0.5 ? 'o' : 'grin'} brow={1} look={t < 5.4 ? [-0.6, -0.8] : [0.6, -0.6]}
        armR={lean > 0.1 ? 2.6 : 0.5} armL={lean > 0.1 ? 2.6 : 0.5} seed={4} bob={t < 5.4 ? 1 : 0} />
      <Shadow position={[fx, 0, fz]} r={0.6} o={0.28} />
      <Fox position={[fx, fMove > 0 && fMove < 1 ? Math.abs(Math.sin(t * 12)) * 0.1 : 0, fz]} rotation={[0, lerp(0.55, 0.15, fMove), 0]} talk={fTalk} walk={fMove > 0 && fMove < 1 ? 1 : 0} look={[0.6, t < 5.4 ? -0.9 : 0]} scale={1.05} seed={4} />
      <MapSheet position={mp} rotation={flying ? flutter(t, 1.2) : [0, 0.3, 0.1]} scale={0.34} kind="old" T={T} />
      <Sparkles position={[px + 0.5, 1.2, pz + 0.7]} T={T} t0={T - t + 9.6} n={14} r={1.1} dur={1.2} color="#ffe27a" />
    </group>
  );
};

/* ===== SAHNA 5 (47-59 s): Misr va bolalarga savol ===== */
export const E1S5: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const { speaking } = useEp();
  const D = portrait ? 1.7 : 1.0;
  const talk = speaking(T, 'pandi');
  const mix = ease(seg(t, 1.6, 2.6));
  const pyr = ease(seg(t, 3.0, 3.8));
  const kids = ease(seg(t, 5.8, 6.8));
  const push = ease(seg(t, 5.6, 12));
  const hop = (a: number) => (t > a && t < a + 0.5 ? Math.sin(Math.PI * seg(t, a, a + 0.5)) * 0.4 : 0);
  return (
    <group>
      <color attach="background" args={['#e98aa8']} />
      <fog attach="fog" args={['#f2a8b0', 40, 120]} />
      <ParisSet dusk={1} />
      <LRig portrait={portrait} pos={[lerp(0, 0.5, push), lerp(2.4, 2.0, push), lerp(9.4, 6.4, push) * D]} look={[lerp(0, 0.7, push), lerp(2.2, 1.7, push), 0]} roll={Math.sin(t * 0.5) * 0.01} />
      <hemisphereLight args={['#ffd2c8', '#8fa0b8', 0.85]} />
      <directionalLight position={[-8, 6, 8]} intensity={1.7} color="#ffc8a0" />
      <pointLight position={[0, 3, 2.5]} intensity={20} color="#8fdcff" distance={9} />
      <Shadow position={[1.0, 0, 0.5]} r={0.95} o={0.3} /><Shadow position={[-1.15, 0, 0.6]} r={0.6} o={0.3} />
      <Pandi3D position={[1.0, hop(3.2), 0.5]} rotation={[0, lerp(-0.45, -0.05, kids), 0]} mouth={talk ? 'talk' : 'grin'} brow={1} look={kids > 0.5 ? [0, 0] : [-0.8, 0.8]} armR={t > 7 ? 2.6 : 1.0} wave={t > 7.2 ? 1 : 0} seed={5} bob={1} />
      <Fox position={[-1.15, hop(3.4), 0.6]} rotation={[0, 0.5, 0]} look={[0.7, 0.8]} scale={1.05} seed={2} />
      <MapSheet position={[0.0, 3.0 + 0.1 * Math.sin(t * 2), 0.9]} rotation={[0, 0, Math.sin(t * 1.4) * 0.03]} scale={0.95} kind="paris" kind2="egypt" mix={mix} glow={ease(seg(t, 1.2, 2.0))} T={T} />
      {pyr > 0.01 && <Pyramid position={[0.1, 4.45 + Math.sin(t * 2.4) * 0.06, 1.0]} s={0.7 * pyr} />}
      <Sparkles position={[0.1, 3.3, 1.4]} T={T} t0={T - t + 1.5} n={18} r={1.8} dur={1.6} />
    </group>
  );
};
