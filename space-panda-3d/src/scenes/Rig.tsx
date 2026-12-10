import React, { useLayoutEffect } from 'react';
import { useThree } from '@react-three/fiber';
import type { V3 } from '../lib/anim';

/** Kamerani har kadrda joylashtiradi (Remotion har kadrni qayta chizadi). */
export const Rig: React.FC<{ pos: V3; look: V3; fov?: number; roll?: number }> = ({ pos, look, fov = 40, roll = 0 }) => {
  const camera = useThree((s) => s.camera) as any;
  useLayoutEffect(() => {
    camera.position.set(...pos);
    camera.fov = fov; camera.updateProjectionMatrix();
    camera.up.set(Math.sin(roll), Math.cos(roll), 0);
    camera.lookAt(...look);
    camera.updateMatrixWorld();
  });
  return null;
};
