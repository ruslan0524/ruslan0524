import React from 'react';
import { Pandi3D, Fox } from '../characters/Pandi3D';
import { Balloon, Shadow, Sparkles } from './props';
import { ParisSet } from './Paris';
import { Rig } from './Rig';
import { SceneProps, seg, ease, easeOut, lerp } from '../lib/anim';
import { useEp } from '../EpisodeContext';

export const Scene4: React.FC<SceneProps> = ({ t, T, portrait }) => {
  const { speaking } = useEp();
  const D = portrait ? 1.75 : 1.0;
  const land = ease(seg(t, 0.0, 2.6));                    // shar tushadi
  const by = lerp(15, 0.5, land), bx = lerp(1.0, 3.4, land);
  const out = seg(t, 3.0, 3.35);                          // Pandi savatdan chiqadi
  const walk = seg(t, 3.0, 4.8);
  const foxX = lerp(-8, -1.15, easeOut(walk)); const foxWalking = walk > 0 && walk < 1 ? 1 : 0;
  const pTalk = speaking(T, 'pandi'), fTalk = speaking(T, 'fox');
  const awe = t < 3.0;
  const hop = t > 3.35 && t < 3.9 ? Math.sin(Math.PI * seg(t, 3.35, 3.9)) * 0.5 : 0;
  const cam1 = ease(seg(t, 0, 3.4));
  const camZoom = ease(seg(t, 11, 15));
  const px = lerp(3.0, 1.0, ease(seg(t, 3.35, 4.2)));
  const burner = t < 2.3 ? 1 : 0;
  return (
    <group>
      <color attach="background" args={['#ffd9b0']} />
      <fog attach="fog" args={['#ffe2c0', 40, 120]} />
      <ParisSet />
      <Rig pos={[lerp(0, 0.2, cam1), lerp(2.0, 2.0, cam1) + Math.sin(t * 0.4) * 0.1, lerp(18, 10.6, cam1) * D * (1 - camZoom * 0.06)]} look={[0.3, lerp(14, 1.7, cam1), 0]} roll={Math.sin(t * 0.5) * 0.01} />
      <hemisphereLight args={['#ffe7c8', '#9fb88a', 0.95]} />
      <directionalLight position={[-8, 8, 8]} intensity={2.1} color="#ffd9a8" />
      <directionalLight position={[8, 4, 4]} intensity={0.45} color="#a8c8ff" />
      {t < 3.35 && <>
        <Balloon position={[bx, by, -1.2]} T={T} burner={burner} rotation={[0, -0.3, 0]} />
        <Pandi3D position={[bx, by - 0.42, -1.2]} scale={0.74} mouth="o" brow={1} look={[0, 1]} armL={1.4} armR={1.4} seed={4} bob={1} rotation={[0, -0.3, 0]} />
      </>}
      {t >= 3.35 && <Balloon position={[3.4, 0.5, -1.2]} T={T} rotation={[0, -0.3, 0]} />}
      <Sparkles position={[bx, 0.2, -1.2]} T={T} t0={T - t + 2.6} n={14} r={1.5} color="#e8dcc0" dur={1.0} />
      {t >= 3.35 && (<>
        <Shadow position={[px, 0, 0.5]} r={0.95} o={0.3} />
        <Pandi3D position={[px, hop, 0.5]} rotation={[0, t > 4.8 ? -0.5 : -0.1, 0]} scale={out > 0.99 ? 1 : 0.4 + 0.6 * out} mouth={pTalk ? 'talk' : t < 5 ? 'o' : 'grin'} brow={0.8}
          look={t > 4.5 ? [-1, 0] : [0, 1.2]} wave={t > 13.5 ? 1 : 0} armR={t < 4.8 ? 1.2 : 0.35} seed={4} bob={1} />
      </>)}
      {t >= 3.0 && <>
        <Shadow position={[foxX, 0, 0.6]} r={0.6} o={0.3} />
        <Fox position={[foxX, 0, 0.6]} rotation={[0, 0.55 + (foxWalking ? 0.3 : 0), 0]} talk={fTalk} walk={foxWalking} look={[1, 0]} scale={1.05} />
      </>}
    </group>
  );
};
