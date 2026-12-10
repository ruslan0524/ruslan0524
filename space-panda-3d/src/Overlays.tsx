import React from 'react';
import { CAPTIONS, SCENE_STARTS } from './lib/timeline';
import { seg, easeBack, clamp } from './lib/anim';
import cues from './lib/cues.json';

const FONT = 'Geist, "Noto Color Emoji", sans-serif';

const outline = (c: string, r: string) => [[1,0],[-1,0],[0,1],[0,-1],[.7,.7],[-.7,.7],[.7,-.7],[-.7,-.7]].map(([x, y]) => `${(x * parseFloat(r)).toFixed(3)}em ${(y * parseFloat(r)).toFixed(3)}em 0 ${c}`).join(',');
export const Captions: React.FC<{ T: number; portrait: boolean; W: number; H: number }> = ({ T, portrait, W, H }) => {
  const idx = SCENE_STARTS.slice(0, 5).findIndex((s, i) => T >= s && T < SCENE_STARTS[i + 1]);
  if (idx < 0) return null;
  const ts = SCENE_STARTS[idx], te = SCENE_STARTS[idx + 1];
  if (T < ts + 0.56 || T > te - 0.2) return null;
  const words = CAPTIONS[idx].split(' ');
  const t0 = ts + 0.55, dur = idx === 4 ? 3.4 : 3.0, out = 1 - seg(T, te - 0.6, te - 0.2);
  const size = portrait ? 64 : 62;
  // Shorts xavfsiz zonasi: pastki ~20% va o'ng ~14% bo'sh
  const box: React.CSSProperties = portrait
    ? { left: 60, top: H * 0.66, width: W - 60 - 170 }
    : { left: 90, top: H * 0.82, width: W - 180 };
  return (
    <div style={{ position: 'absolute', ...box, display: 'flex', justifyContent: 'center', opacity: out }}>
      <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: size, lineHeight: 1.18, color: '#fff', textAlign: 'center', background: 'rgba(24,16,40,.66)', borderRadius: 34, padding: '14px 30px' }}>
        {words.map((w, k) => {
          const p = seg(T, t0 + (k / words.length) * dur, t0 + (k / words.length) * dur + 0.32);
          const b = easeBack(p);
          return (
            <span key={k} style={{ display: 'inline-block', opacity: clamp(p * 2), transform: `translateY(${(1 - b) * 26}px) scale(${0.6 + 0.4 * b})`, textShadow: outline('#1a1226', '.07') + ', 0 .09em 0 rgba(0,0,0,.35)', marginRight: '0.28em' }}>{w}</span>
          );
        })}
      </div>
    </div>
  );
};

export const Countdown: React.FC<{ T: number; portrait: boolean; W: number; H: number }> = ({ T, portrait, H }) => {
  const items: [number, number, string][] = [[cues.countdown.three, cues.countdown.two - 0.04, '3'], [cues.countdown.two, cues.countdown.one - 0.04, '2'], [cues.countdown.one, cues.countdown.one + 0.75, '1']];
  const it = items.find(([a, b]) => T >= a && T < b);
  if (!it) return null;
  const [a, b, s] = it;
  const pop = easeBack(seg(T, a, a + 0.22)), fade = 1 - seg(T, b - 0.12, b);
  return (
    <div style={{ position: 'absolute', left: 0, right: 0, top: portrait ? H * 0.17 : H * 0.1, textAlign: 'center', fontFamily: FONT, fontWeight: 700, fontSize: portrait ? 380 : 330, lineHeight: 1, color: '#fff', opacity: fade, transform: `scale(${0.4 + 0.6 * pop})`, textShadow: outline('#ff4057', '.035') + ', 0 10px 0 rgba(0,0,0,.3)' }}>{s}</div>
  );
};

export const Flash: React.FC<{ T: number }> = ({ T }) => {
  const k = Math.max(...cues.transitions.map((b) => Math.max(0, 1 - Math.abs(T - b) / 0.4)));
  if (k <= 0) return null;
  return <div style={{ position: 'absolute', inset: 0, background: `radial-gradient(circle at 50% 50%, rgba(255,255,255,${k}) 0%, rgba(170,210,255,${k * 0.95}) 55%, rgba(110,150,255,${k * 0.9}) 100%)`, opacity: Math.pow(k, 1.3) }} />;
};

export const SubscribePill: React.FC<{ T: number; portrait: boolean; W: number; H: number }> = ({ T, portrait, H }) => {
  const a = 38.6;
  const p = easeBack(seg(T, a, a + 0.5));
  if (p <= 0) return null;
  const bell = Math.sin((T - a) * 14) * 14 * (1 - seg(T, a + 0.4, a + 1.6));
  return (
    <div style={{ position: 'absolute', left: 0, right: portrait ? 150 : 0, top: portrait ? H * 0.1 : H * 0.07, display: 'flex', justifyContent: 'center', transform: `scale(${p})` }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 22, background: '#e5261f', border: '8px solid #1c1526', borderRadius: 80, padding: '18px 44px', fontFamily: FONT, fontWeight: 700, fontSize: portrait ? 62 : 64, color: '#fff' }}>
        Obuna boʻling <span style={{ display: 'inline-block', transform: `rotate(${bell}deg)`, transformOrigin: '50% 10%' }}>🔔</span>
      </div>
    </div>
  );
};
