import React from 'react';
import { Pandi3D, Fox } from '../characters/Pandi3D';
import { Shadow, MapSheet, Pyramid, Sparkles } from './props';
import { ParisSet } from './Paris';
import { Rig } from './Rig';
import { SceneProps, seg, ease, easeBack, lerp } from '../lib/anim';
import { useEp } from '../EpisodeContext';

export const Scene5: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const { speaking } = useEp();
  const D = portrait ? 1.7 : 1.0;
  const talk = speaking(T, 'pandi');
  const mix = ease(seg(t, 1.0, 2.0));
  const pyr = easeBack(seg(t, 1.8, 2.6));
  const pull = ease(seg(t, 4, 8));
  const hop = (a: number) => (t > a && t < a + 0.5 ? Math.sin(Math.PI * seg(t, a, a + 0.5)) * 0.4 : 0);
  return (
    <group>
      <color attach="background" args={['#e98aa8']} />
      <fog attach="fog" args={['#f2a8b0', 40, 120]} />
      <ParisSet dusk={1} />
      <Rig pos={[0, lerp(2.2, 2.6, pull), lerp(8.6, 11.5, pull) * D]} look={[0, lerp(1.9, 1.7, pull), 0]} roll={Math.sin(t * 0.5) * 0.01} />
      <hemisphereLight args={['#ffd2c8', '#8fa0b8', 0.85]} />
      <directionalLight position={[-8, 6, 8]} intensity={1.7} color="#ffc8a0" />
      <pointLight position={[0, 3, 2.5]} intensity={20} color="#8fdcff" distance={9} />
      <Shadow position={[1.0, 0, 0.5]} r={0.95} o={0.3} /><Shadow position={[-1.15, 0, 0.6]} r={0.6} o={0.3} />
      <Pandi3D position={[1.0, hop(2.0) + hop(3.4), 0.5]} rotation={[0, -0.45, 0]} mouth={talk ? 'talk' : 'grin'} brow={1} look={[-0.8, 0.8]} armR={t > 6 ? 2.6 : 1.0} wave={t > 6.2 ? 1 : 0} seed={5} bob={1} />
      <Fox position={[-1.15, 0, 0.6]} rotation={[0, 0.5, 0]} look={[0.7, 0.8]} scale={1.05} seed={2} />
      <MapSheet position={[0.0, 3.0, 0.9 + 0.1 * Math.sin(t * 2)]} rotation={[0, 0, Math.sin(t * 1.4) * 0.03]} scale={0.95} kind="paris" kind2="egypt" mix={mix} glow={1} T={T} />
      {pyr > 0.01 && <Pyramid position={[0.1, 4.45 + Math.sin(t * 2.4) * 0.06, 1.0]} s={0.7 * pyr} />}
      <Sparkles position={[0.1, 3.3, 1.4]} T={T} t0={T - t + 1.0} n={18} r={1.8} dur={1.6} />
      <Sparkles position={[0.1, 4.3, 1.4]} T={T} t0={T - t + 1.9} n={14} r={1.3} color="#fff" dur={1.4} />
    </group>
  );
};
