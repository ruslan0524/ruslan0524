import React from 'react';
import { seg, ease, easeBack, clamp } from './lib/anim';
import { useEp } from './EpisodeContext';

export const FONT = 'Geist, "Noto Sans", sans-serif';
const outline = (c: string, r: number) => [[1, 0], [-1, 0], [0, 1], [0, -1], [.7, .7], [-.7, .7], [.7, -.7], [-.7, -.7]].map(([x, y]) => `${(x * r).toFixed(3)}em ${(y * r).toFixed(3)}em 0 ${c}`).join(',');
const TINT: Record<string, string> = { pandi: 'rgba(36,24,52,.74)', fox: 'rgba(92,40,10,.78)' };
const NAME: Record<string, string> = { pandi: 'Pandi', fox: 'Tulki' };

const hl = (w: string, list?: string[]) => !!list?.some((h) => w.replace(/[^\p{L}\p{N}]/gu, '').toLowerCase().startsWith(h.toLowerCase()));
/** Dialog taglavhalari: har bir qator o'z ovozi bilan (so'zma-so'z karaoke) */
export const Captions: React.FC<{ T: number; portrait: boolean; W: number; H: number }> = ({ T, portrait, W, H }) => {
  const { LINES, EP } = useEp();
  if (EP.endCard && T >= EP.endCard.start) return null;
  const line = LINES.find((l) => T >= l.start - 0.1 && T <= l.end + 0.5);
  if (!line) return null;
  const words = line.text.split(' ');
  const dur = line.end - line.start;
  const fade = clamp(seg(T, line.start - 0.1, line.start + 0.1)) * (1 - seg(T, line.end + 0.3, line.end + 0.5));
  const size = portrait ? 62 : 54;
  const box: React.CSSProperties = portrait ? { left: 60, bottom: H * 0.15, width: W - 230 } : { left: 160, bottom: H * 0.06, width: W - 320 };
  return (
    <div style={{ position: 'absolute', ...box, display: 'flex', justifyContent: 'center', opacity: fade }}>
      <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: size, lineHeight: 1.2, color: '#fff', textAlign: 'center', background: TINT[line.speaker] ?? TINT.pandi, borderRadius: 34, padding: '14px 30px 18px' }}>
        <div style={{ fontSize: size * 0.62, color: line.speaker === 'fox' ? '#ffb36b' : '#ffd96a', marginBottom: 2, textShadow: 'none' }}>{NAME[line.speaker]}</div>
        {words.map((w, k) => {
          const p = seg(T, line.start + (k / words.length) * dur * 0.92, line.start + (k / words.length) * dur * 0.92 + 0.22);
          const b = easeBack(p);
          return <span key={k} style={{ display: 'inline-block', opacity: clamp(p * 2), transform: `translateY(${(1 - b) * 22}px) scale(${0.7 + 0.3 * b})`, color: hl(w, EP.highlight) ? '#ffd96a' : '#fff', textShadow: outline('#1a1226', 0.06), marginRight: '0.28em' }}>{w}</span>;
        })}
      </div>
    </div>
  );
};

/** Boshlang'ich sarlavha */
export const TitleCard: React.FC<{ T: number; portrait: boolean; H: number }> = ({ T, portrait, H }) => {
  const { EP } = useEp();
  if (!EP.titleCard) return null;
  const a = seg(T, 0.2, 0.9) * (1 - seg(T, 3.4, 4.0));
  if (a <= 0) return null;
  const p = easeBack(seg(T, 0.2, 1.0));
  return (
    <div style={{ position: 'absolute', left: 0, right: portrait ? 150 : 0, top: portrait ? H * 0.09 : H * 0.07, textAlign: 'center', fontFamily: FONT, fontWeight: 700, opacity: a, transform: `scale(${0.8 + 0.2 * p})` }}>
      <div style={{ fontSize: portrait ? 118 : 100, color: '#fff', textShadow: outline('#2c6a3a', 0.07) + ', 0 .08em 0 rgba(0,0,0,.25)' }}>{EP.titleCard.title}</div>
      <div style={{ fontSize: portrait ? 50 : 42, color: '#ffe27a', textShadow: outline('#2c6a3a', 0.07) }}>{EP.titleCard.sub}</div>
    </div>
  );
};
/** Uxlab yotgan Pandi uchun "Zzz" */
export const Zzz: React.FC<{ T: number; portrait: boolean; H: number }> = ({ T, portrait, H }) => {
  const { EP } = useEp();
  if (!EP.zzz || T > 1.4) return null;
  return (
    <div style={{ position: 'absolute', left: portrait ? 640 : 1130, top: portrait ? H * 0.34 : H * 0.28, fontFamily: FONT, fontWeight: 700, color: '#fff' }}>
      {['Z', 'z', 'z'].map((c, i) => {
        const u = ((T * 0.9 + i * 0.28) % 1.2) / 1.2;
        return <div key={i} style={{ position: 'absolute', left: i * 46 + u * 30, top: -u * 120 - i * 20, fontSize: 70 - i * 14, opacity: 1 - u, textShadow: outline('#3a5a8a', 0.07) }}>{c}</div>;
      })}
    </div>
  );
};
/** Oxirgi karta: savol. Taglavha bilan bir xil joyda (pastda), bir vaqtda faqat bitta yozuv */
export const EndCard: React.FC<{ T: number; portrait: boolean; W: number; H: number }> = ({ T, portrait, W, H }) => {
  const { EP } = useEp();
  const s = EP.endCard.start;
  const a = seg(T, s, s + 0.4);
  if (a <= 0) return null;
  const p = easeBack(seg(T, s, s + 0.5));
  const size = portrait ? 62 : 54;
  const box: React.CSSProperties = portrait ? { left: 60, bottom: H * 0.15, width: W - 230 } : { left: 160, bottom: H * 0.06, width: W - 320 };
  return (
    <div style={{ position: 'absolute', ...box, display: 'flex', justifyContent: 'center', opacity: a, transform: `scale(${0.92 + 0.08 * p})`, transformOrigin: '50% 100%' }}>
      <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: size, lineHeight: 1.2, color: '#fff', textAlign: 'center', background: 'rgba(90,42,122,.82)', borderRadius: 34, padding: '14px 30px 18px', textShadow: outline('#1a1226', 0.06) }}>
        {EP.endCard.text}
        {EP.endCard.sub && <div style={{ fontSize: size * 0.72, color: '#ffd96a', marginTop: 6 }}>{EP.endCard.sub}</div>}
      </div>
    </div>
  );
};
export const Flash: React.FC<{ T: number }> = ({ T }) => {
  const { EP } = useEp();
  const b = EP.scenes.slice(1).map((s) => s.start).map((x) => Math.max(0, 1 - Math.abs(T - x) / 0.3));
  const k = Math.max(...b); if (k <= 0) return null;
  return <div style={{ position: 'absolute', inset: 0, background: '#fff', opacity: k * 0.9 }} />;
};

/** Muhim fakt nishoni (masalan "1889"): bola ko'zi bilan ushlab olishi uchun */
export const Badges: React.FC<{ T: number; portrait: boolean; H: number }> = ({ T, portrait, H }) => {
  const { EP } = useEp();
  const b = (EP.badges ?? []).find((x) => T >= x.start && T <= x.end);
  if (!b) return null;
  const a = seg(T, b.start, b.start + 0.4) * (1 - seg(T, b.end - 0.4, b.end));
  const p = easeBack(seg(T, b.start, b.start + 0.5));
  return (
    <div style={{ position: 'absolute', left: 0, right: portrait ? 150 : 0, top: portrait ? H * (b.y ?? 0.1) : H * ((b.y ?? 0.1) * 0.8), textAlign: 'center', fontFamily: FONT, fontWeight: 700, opacity: a, transform: `scale(${0.6 + 0.4 * p}) rotate(-3deg)` }}>
      <div style={{ fontSize: portrait ? 150 : 120, color: '#ffe27a', textShadow: outline('#6a3a10', 0.06) + ', 0 .06em 0 rgba(0,0,0,.3)' }}>{b.text}</div>
      {b.sub && <div style={{ fontSize: portrait ? 50 : 40, color: '#fff', textShadow: outline('#6a3a10', 0.07) }}>{b.sub}</div>}
    </div>
  );
};
