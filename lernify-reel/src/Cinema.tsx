import React, { useEffect, useMemo, useState } from 'react';
import { AbsoluteFill, Easing, Img, continueRender, delayRender, interpolate, staticFile, useCurrentFrame } from 'remotion';
import { CameraMotionBlur } from '@remotion/motion-blur';
import { Background, FONT, FONT_CSS, GOLD, Headline, IO, OUT, Streak, rng, seg } from './Lernify';
import { CSCENES, CScene, FINAL, INTRO, Key, SHH, SW, TABS } from './cinema';
import type { Rect } from './timeline';

const GOLD2 = '#FFE49A', DEEP = '#0B0620';
const lerp = (a: number, b: number, p: number) => a + (b - a) * p;
const BACK = Easing.out(Easing.back(1.5));

/* ---------- 3D chuqurlikli (extrude) matn ---------- */
const Extrude: React.FC<{ text: string; size: number; layers?: number; step?: number; face?: React.CSSProperties; spacing?: number }> = ({ text, size, layers = 14, step = 4, face, spacing = 0 }) => (
  <span style={{ position: 'relative', display: 'inline-block', transformStyle: 'preserve-3d', fontFamily: FONT, fontWeight: 700, fontSize: size, lineHeight: 1, letterSpacing: spacing }}>
    {Array.from({ length: layers }, (_, i) => (
      <span key={i} style={{ position: 'absolute', left: 0, top: 0, transform: `translateZ(${-(layers - i) * step}px)`, color: `rgb(${30 + (i / layers) * 70},${10 + (i / layers) * 25},${90 + (i / layers) * 110})`, whiteSpace: 'pre' }}>{text}</span>
    ))}
    <span style={{ position: 'relative', whiteSpace: 'pre', background: `linear-gradient(180deg, #FFF3C4 0%, ${GOLD} 48%, #F29A0C 100%)`, WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', filter: 'drop-shadow(0 0 18px rgba(255,201,60,.55))', ...face }}>{text}</span>
  </span>
);


/* ---------- Yangi logotip (foydalanuvchi bergan fayl: mark + oq so'z belgisi) ---------- */
const MARK_AR = 597 / 600, WORD_AR = 883 / 266; // rasm o'lchamlari (eni / bo'yi)
const LogoNew: React.FC<{ t: number; T: number; markW: number; word?: boolean }> = ({ t, T, markW, word = true }) => {
  const sp = Easing.out(Easing.back(1.6));
  const s = seg(t, 0, 0.9, sp), blur = (1 - seg(t, 0, 0.7)) * 28, ring = seg(t, 0.1, 1.5);
  const glint = seg(t, 0.55, 1.35, IO), glow = 0.65 + 0.35 * Math.sin(T * 2.2);
  const markH = markW / MARK_AR, wordW = markW * 1.49, wordH = wordW / WORD_AR;
  const wp = seg(t, 0.45, 1.05);
  return (
    <div style={{ position: 'relative', width: markW, display: 'flex', flexDirection: 'column', alignItems: 'center', opacity: seg(t, 0, 0.3) }}>
      <div style={{ position: 'absolute', left: '50%', top: markH / 2 - 380, width: 760, height: 760, marginLeft: -380, borderRadius: '50%', border: `4px solid rgba(255,201,60,${0.75 * (1 - ring)})`, transform: `scale(${0.25 + ring * 1.6})` }} />
      <div style={{ position: 'absolute', left: '50%', top: markH / 2 - 330, width: 660, height: 660, marginLeft: -330, borderRadius: '50%', background: `radial-gradient(circle, rgba(139,92,246,${0.6 * glow}) 0%, rgba(139,92,246,0) 66%)` }} />
      <div style={{ position: 'relative', width: markW, height: markH, transform: `scale(${0.4 + 0.6 * s}) translateY(${Math.sin(T * 1.7) * 6}px)`, filter: `blur(${blur}px) drop-shadow(0 0 ${30 * glow}px rgba(139,92,246,.85)) drop-shadow(0 18px 30px rgba(0,0,0,.45))` }}>
        <Img src={staticFile('brand/logo_mark.png')} style={{ width: markW, height: markH }} />
        <div style={{ position: 'absolute', inset: 0, WebkitMaskImage: `url(${staticFile('brand/logo_mark.png')})`, WebkitMaskSize: '100% 100%', maskImage: `url(${staticFile('brand/logo_mark.png')})`, maskSize: '100% 100%', overflow: 'hidden' }}>
          <div style={{ position: 'absolute', top: '-10%', bottom: '-10%', width: '34%', left: `${-40 + glint * 150}%`, background: 'linear-gradient(100deg, transparent, rgba(255,255,255,.85), transparent)', transform: 'skewX(-16deg)' }} />
        </div>
      </div>
      {word && <Img src={staticFile('brand/logo_word.png')} style={{ width: wordW, height: wordH, marginTop: markW * 0.1, opacity: wp, transform: `translateY(${(1 - wp) * 40}px)`, filter: `blur(${(1 - wp) * 12}px) drop-shadow(0 4px 24px rgba(10,4,40,.6))` }} />}
    </div>
  );
};

/* ---------- Fokus holati (kamera + spotlight) ---------- */
type FS = { cx: number; cy: number; z: number; rect: Rect | null; dim: number; label?: string; labelA: number };
const stateOf = (k: Key): { cx: number; cy: number; z: number; rect: Rect | null } => k.rect ? { cx: k.rect.x + k.rect.w / 2, cy: k.rect.y + k.rect.h / 2, z: k.z, rect: k.rect } : { cx: SW / 2, cy: SHH / 2, z: 1, rect: null };
const focusAt = (keys: Key[], t: number): FS => {
  let i = -1; keys.forEach((k, j) => { if (t >= k.t) i = j; });
  const wide = { cx: SW / 2, cy: SHH / 2, z: 1, rect: null as Rect | null };
  if (i < 0) return { ...wide, dim: 0, labelA: 0 };
  const cur = stateOf(keys[i]); const prev = i > 0 ? stateOf(keys[i - 1]) : wide;
  const p = seg(t - keys[i].t, 0, 0.62, IO);
  const rect = cur.rect ? (prev.rect ? { x: lerp(prev.rect.x, cur.rect.x, p), y: lerp(prev.rect.y, cur.rect.y, p), w: lerp(prev.rect.w, cur.rect.w, p), h: lerp(prev.rect.h, cur.rect.h, p) } : cur.rect) : prev.rect;
  const dim = cur.rect ? (prev.rect ? 1 : p) : 1 - p;
  const next = keys[i + 1]; const labelA = keys[i].label ? seg(t - keys[i].t, 0.3, 0.7) * (next ? 1 - seg(t, next.t - 0.1, next.t + 0.2) : 1) : 0;
  return { cx: lerp(prev.cx, cur.cx, p), cy: lerp(prev.cy, cur.cy, p), z: lerp(prev.z, cur.z, p), rect, dim, label: keys[i].label, labelA };
};

/* ---------- Telefon kirish/chiqish koreografiyasi (har sahna alohida) ---------- */
const choreo = (id: CScene['id'], t: number, dur: number) => {
  const out = seg(t, dur, dur + 0.85, IO);
  let x = 0, y = 0, rx = 4, ry = -12, rz = 0, sc = 1, op = 1;
  if (id === 'bosh') { const inn = seg(t, 0, 1.5, OUT), orb = seg(t, 0, dur, Easing.inOut(Easing.sin)); ry = -78 + 66 * inn + 22 * orb + 78 * out; x = -280 * (1 - inn) + 820 * out; y = 150 * (1 - inn); sc = 0.7 + 0.3 * inn; rz = -4 * (1 - inn); op = Math.min(1, inn * 3) * (1 - out); }
  if (id === 'grammatika') { const inn = seg(t, 0, 1.15, OUT); x = -980 * (1 - inn); ry = 60 - 72 * inn + 22 * out; rz = 14 * (1 - inn) + 10 * out; sc = 0.86 + 0.14 * inn - 0.2 * out; y = -1250 * out; rx = 4 - 38 * out; op = inn > 0 ? 1 - out : 0; }
  if (id === 'yutuqlar') { const inn = seg(t, 0, 1.3, BACK); y = 1500 * (1 - inn) + 100 * out; rx = -72 * (1 - inn) + 4; ry = 26 * (1 - inn) - 10 - 60 * out; x = -820 * out; sc = 1 - 0.4 * out; op = seg(t, 0, 0.2) * (1 - out); rz = 8 * (1 - inn); }
  if (id === 'lugat') { const inn = seg(t, 0, 1.25, OUT); y = -1400 * (1 - inn) + 160 * out; rx = 58 * (1 - inn) + 4 - 20 * out; rz = -24 * (1 - inn); ry = -8 + 12 * seg(t, 0.8, dur, IO); sc = 1 + 0.9 * out; op = seg(t, 0, 0.15) * (1 - out); }
  return { x, y, rx, ry, rz, sc, op };
};

/* ---------- Telefon (asl skrinshot + o'z qobig'im; interfeys o'zgarmaydi) ---------- */
const PWo = 640, BZ = 12, SWp = PWo - 2 * BZ, K = SWp / SW, SHp = Math.round(K * SHH), PHo = SHp + 2 * BZ;
const Tapper: React.FC<{ tap: { t: number; x: number; y: number }; t: number }> = ({ tap, t }) => {
  const d = t - tap.t; if (d < -0.1 || d > 1.1) return null;
  const press = seg(d, -0.1, 0.12), rel = seg(d, 0.12, 1.0);
  return (
    <div style={{ position: 'absolute', left: tap.x * K, top: tap.y * K, width: 0, height: 0 }}>
      <div style={{ position: 'absolute', width: 80, height: 80, marginLeft: -40, marginTop: -40, borderRadius: '50%', background: 'radial-gradient(circle, rgba(255,228,154,.95), rgba(255,201,60,.25) 60%, transparent 72%)', opacity: press * (1 - seg(d, 0.2, 0.6)), transform: `scale(${1.2 - 0.25 * press})` }} />
      <div style={{ position: 'absolute', width: 420, height: 420, marginLeft: -210, marginTop: -210, borderRadius: '50%', border: `5px solid rgba(255,214,120,${0.9 * (1 - rel)})`, transform: `scale(${0.1 + rel * 0.9})`, boxShadow: `0 0 40px rgba(255,201,60,${0.6 * (1 - rel)})` }} />
    </div>
  );
};

const PhoneC: React.FC<{ s: CScene; T: number }> = ({ s, T }) => {
  const t = T - s.from, dur = s.to - s.from;
  const c = choreo(s.id, t, dur);
  const f = focusAt(s.keys, t);
  const idleY = Math.sin(T * 1.3 + s.from) * 9;
  const sweep = seg(t, 0.4, 1.8, IO);
  const spin = s.swapAt ? 360 * seg(t, s.swapAt - 0.45, s.swapAt + 0.45, IO) : 0;
  const img = s.swapAt && t >= s.swapAt ? s.img2! : s.img;
  const scr: 1 | 2 = s.swapAt && t >= s.swapAt ? 2 : 1;
  const rectPx = f.rect ? { left: f.rect.x * K - 8, top: f.rect.y * K - 8, width: f.rect.w * K + 16, height: f.rect.h * K + 16 } : null;
  const pulse = 0.5 + 0.5 * Math.sin(T * 6);
  const layers = [-5, -10, -15, -20, -26, -32];
  const hid = { backfaceVisibility: 'hidden' as const };
  return (
    <div style={{ position: 'absolute', left: 540 - PWo / 2, top: 540, width: PWo, height: PHo, opacity: c.op, perspective: 2400, perspectiveOrigin: '50% 35%' }}>
      <div style={{ position: 'absolute', inset: 0, transformStyle: 'preserve-3d', transform: `translate(${c.x}px, ${c.y + idleY}px) rotateX(${c.rx}deg) rotateY(${c.ry + spin + Math.sin(T * 0.9) * 1.8}deg) rotateZ(${c.rz}deg) scale(${c.sc})` }}>
        <div style={{ position: 'absolute', inset: 0, transformStyle: 'preserve-3d', transform: `scale(${f.z}) translate(${-(f.cx - SW / 2) * K}px, ${-(f.cy - SHH / 2) * K}px)`, transformOrigin: '50% 50%' }}>
          <div style={{ position: 'absolute', left: -170, right: -170, top: 60, bottom: 60, transform: 'translateZ(-200px)', background: 'radial-gradient(ellipse, rgba(139,92,246,.6) 0%, rgba(139,92,246,0) 66%)', filter: 'blur(34px)' }} />
          {layers.map((zz, i) => <div key={i} style={{ position: 'absolute', inset: 0, borderRadius: 70, background: `linear-gradient(160deg, #2a1470, #0a0620 ${60 + i * 4}%)`, transform: `translateZ(${zz}px)` }} />)}
          <div style={{ position: 'absolute', inset: 0, borderRadius: 70, boxShadow: '0 0 80px rgba(139,92,246,.6)', transform: 'translateZ(-2px)' }} />
          {/* qobiq */}
          <div style={{ position: 'absolute', inset: 0, borderRadius: 70, background: '#0b0720', border: '3px solid rgba(150,112,255,.9)', boxSizing: 'border-box', ...hid }} />
          {/* ekran: asl skrinshot */}
          <div style={{ position: 'absolute', left: BZ, top: BZ, width: SWp, height: SHp, borderRadius: 58, overflow: 'hidden', transform: 'translateZ(1px)', ...hid }}>
            <Img src={staticFile(img)} style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }} />
            <div style={{ position: 'absolute', top: 0, bottom: 0, width: '40%', left: `${-60 + sweep * 170}%`, background: 'linear-gradient(100deg, transparent, rgba(255,255,255,.22), transparent)', transform: 'skewX(-14deg)' }} />
            {rectPx && <div style={{ position: 'absolute', ...rectPx, borderRadius: 28, boxShadow: `0 0 0 2400px rgba(7,3,24,${0.62 * f.dim})` }} />}
            <ScreenFx s={s} t={t} />
          </div>
          <div style={{ position: 'absolute', left: BZ, top: BZ, width: SWp, height: SHp, transform: 'translateZ(3px)', ...hid }}>
            {rectPx && <div style={{ position: 'absolute', ...rectPx, borderRadius: 28, border: `4px solid ${GOLD}`, opacity: f.dim, background: 'rgba(255,201,60,.07)', boxShadow: `0 0 ${26 + pulse * 24}px rgba(255,201,60,${0.5 + pulse * 0.25}), inset 0 0 26px rgba(255,201,60,.2)` }} />}
            {s.id === 'grammatika' && <TabSeq t={t} />}
            {scr === 1 && s.taps?.map((tp, i) => <Tapper key={i} tap={tp} t={t} />)}
          </div>
        </div>
      </div>
    </div>
  );
};

/* Ramka A1→A2→B1→B2 */
const TabSeq: React.FC<{ t: number }> = ({ t }) => {
  const t0 = 1.0, step = 0.3; const idx = Math.min(3, Math.max(0, Math.floor((t - t0) / step)));
  const a = seg(t, t0 - 0.15, t0 + 0.15) * (1 - seg(t, 2.15, 2.45));
  if (a <= 0) return null;
  const prev = TABS[Math.max(0, idx - 1)], cur = TABS[idx]; const m = idx === 0 ? 1 : seg(t - t0 - idx * step, 0, 0.18, IO);
  const x0 = lerp(prev[0], cur[0], m), x1 = lerp(prev[1], cur[1], m);
  return <div style={{ position: 'absolute', left: x0 * K - 4, top: 483 * K - 4, width: (x1 - x0) * K + 8, height: 84 * K + 8, borderRadius: 20, border: `4px solid ${GOLD2}`, boxShadow: '0 0 32px rgba(255,201,60,.85), inset 0 0 18px rgba(255,201,60,.35)', opacity: a, background: 'rgba(255,255,255,.08)' }} />;
};

/* Ekran ustidagi sahnaga xos effektlar: progress yorug'lik chizig'i, halqa yoyi */
const ScreenFx: React.FC<{ s: CScene; t: number }> = ({ s, t }) => {
  const bar = (x0: number, x1: number, y: number, h: number, a0: number) => {
    const p = seg(t, a0, a0 + 0.9, IO); const a = seg(t, a0, a0 + 0.15) * (1 - seg(t, a0 + 0.8, a0 + 1.1));
    return <div style={{ position: 'absolute', left: x0 * K, top: y * K - 3, width: (x1 - x0) * K, height: h * K + 6, overflow: 'hidden', borderRadius: 8, opacity: a }}><div style={{ position: 'absolute', top: 0, bottom: 0, width: 90, left: p * ((x1 - x0) * K + 90) - 90, background: 'linear-gradient(90deg, transparent, rgba(255,240,190,.95), transparent)', boxShadow: '0 0 24px rgba(255,214,120,.9)' }} /></div>;
  };
  if (s.id === 'bosh') return <>{bar(78, 642, 903, 14, 1.25)}</>;
  if (s.id === 'yutuqlar') {
    const cx = 146 * K, cy = 990 * K, R2 = 92 * K, circ = 2 * Math.PI * R2; const p = seg(t, 2.0, 3.0, IO) * 0.51; const a = seg(t, 1.9, 2.2) * (1 - seg(t, 3.3, 3.6));
    return (
      <>
        <svg width={SWp} height={SHp} style={{ position: 'absolute', left: 0, top: 0, opacity: a, overflow: 'visible' }}>
          <circle cx={cx} cy={cy} r={R2} fill="none" stroke="rgba(255,201,60,.18)" strokeWidth={5} />
          <circle cx={cx} cy={cy} r={R2} fill="none" stroke={GOLD2} strokeWidth={7} strokeLinecap="round" strokeDasharray={`${circ * p} ${circ}`} transform={`rotate(-90 ${cx} ${cy})`} style={{ filter: 'drop-shadow(0 0 10px rgba(255,201,60,.95))' }} />
        </svg>
        {bar(262, 464, 963, 16, 2.4)}
      </>
    );
  }
  return null;
};

/* ---------- HUD: sahna ustidagi 3D grafikalar (ekran koordinatalarida) ---------- */
const Chip3D: React.FC<{ label: string; x: number; y: number; t: number; at: number; on: number; T: number; i: number }> = ({ label, x, y, t, at, on, T, i }) => {
  const p = seg(t, at, at + 0.7, BACK); if (p <= 0) return null;
  return (
    <div style={{ position: 'absolute', left: x, top: y + Math.sin(T * 1.6 + i) * 12, perspective: 900, opacity: seg(t, at, at + 0.2) * (1 - seg(t, 3.0, 3.4)) }}>
      <div style={{ transform: `translateZ(${(1 - p) * -300}px) rotateY(${(1 - p) * 80 + Math.sin(T + i) * 9}deg) rotateX(${Math.cos(T * 1.2 + i) * 6}deg) scale(${(0.7 + 0.3 * p) * (1 + 0.28 * on)})`, transformStyle: 'preserve-3d' }}>
        <Extrude text={label} size={84} layers={10} step={3} face={on > 0.3 ? { filter: 'drop-shadow(0 0 34px rgba(255,214,120,1))' } : undefined} />
      </div>
    </div>
  );
};

const Star: React.FC<{ x: number; y: number; s: number; rot: number; o: number }> = ({ x, y, s, rot, o }) => (
  <svg width={s} height={s} viewBox="0 0 24 24" style={{ position: 'absolute', left: x, top: y, opacity: o, transform: `rotate(${rot}deg)`, filter: 'drop-shadow(0 0 14px rgba(255,201,60,.9))' }}>
    <defs><linearGradient id="sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#FFF3C4" /><stop offset="1" stopColor="#F29A0C" /></linearGradient></defs>
    <path d="M12 1.5l3.1 6.6 7.2.9-5.3 5 1.4 7.2L12 17.6 5.6 21.2 7 14l-5.3-5 7.2-.9z" fill="url(#sg)" />
  </svg>
);

const Hud: React.FC<{ s: CScene; T: number }> = ({ s, T }) => {
  const t = T - s.from, dur = s.to - s.from;
  const f = focusAt(s.keys, t);
  const vis = seg(t, 0.2, 0.5) * (1 - seg(t, dur - 0.1, dur + 0.3));
  const label = f.label && f.labelA > 0 ? (
    <div style={{ position: 'absolute', left: 0, right: 0, top: 492, display: 'flex', justifyContent: 'center', opacity: f.labelA, transform: `translateY(${(1 - f.labelA) * 22}px)` }}>
      <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: 40, color: '#fff', padding: '12px 36px 16px', borderRadius: 999, background: 'rgba(40,18,100,.66)', border: '2px solid rgba(255,214,120,.85)', boxShadow: '0 0 40px rgba(139,92,246,.7)', backdropFilter: 'blur(8px)' }}>{f.label}</div>
    </div>
  ) : null;
  let extra: React.ReactNode = null;
  if (s.id === 'grammatika') {
    const idx = Math.floor((t - 1.0) / 0.3); const lv = ['A1', 'A2', 'B1', 'B2'];
    const pos = [[120, 1470], [340, 1470], [560, 1470], [780, 1470]];
    extra = lv.map((l, i) => <Chip3D key={l} label={l} x={pos[i][0]} y={pos[i][1]} t={t} at={0.9 + i * 0.3} on={idx === i && t < 2.3 ? 1 : 0} T={T} i={i} />);
  }
  if (s.id === 'yutuqlar') {
    const cnt = Math.round(202 * seg(t, 0.7, 1.7, IO)); const a = seg(t, 0.65, 1.0) * (1 - seg(t, 1.7, 2.1));
    const stars = useMemo(() => { const r = rng(5); return Array.from({ length: 12 }, () => ({ a: r() * 6.28, d: 260 + r() * 320, s: 40 + r() * 60, v: 0.5 + r(), rs: (r() - 0.5) * 200 })); }, []);
    const burst = seg(t, 0.8, 3.0, OUT);
    extra = (
      <>
        <div style={{ position: 'absolute', left: 0, right: 0, top: 640, display: 'flex', justifyContent: 'center', opacity: a, perspective: 1000 }}>
          <div style={{ transform: `rotateY(${Math.sin(T * 1.8) * 14}deg) rotateX(${(1 - seg(t, 0.65, 1.2)) * 70}deg) scale(${0.8 + 0.25 * seg(t, 0.65, 1.4, BACK)})`, transformStyle: 'preserve-3d' }}><Extrude text={`${cnt} XP`} size={150} layers={14} step={4} /></div>
        </div>
        {stars.map((st, i) => {
          const d = st.d * burst * st.v; const x = 540 + Math.cos(st.a) * d - st.s / 2, y = 1020 + Math.sin(st.a) * d * 0.8 - st.s / 2 - burst * 120;
          return <Star key={i} x={x} y={y} s={st.s} rot={st.rs * burst + T * 40 * (i % 2 ? 1 : -1)} o={seg(t, 0.8, 1.2) * (1 - seg(t, 2.7, 3.4)) * (0.55 + 0.45 * Math.sin(T * 4 + i))} />;
        })}
      </>
    );
  }
  if (s.id === 'lugat') {
    const a = seg(t, 1.9, 2.4, BACK) * (1 - seg(t, 3.2, 3.6));
    const waves = [0, 1, 2, 3].map((k) => { const p = ((t - 2.4 - k * 0.38) / 1.5); return p > 0 && p < 1 ? p : -1; });
    extra = (
      <>
        <div style={{ position: 'absolute', left: 0, right: 0, top: 620, display: 'flex', justifyContent: 'center', opacity: a, perspective: 1100 }}>
          <div style={{ transform: `translateZ(${(1 - a) * -400}px) rotateY(${Math.sin(T * 1.5) * 16}deg) rotateX(${-8 + Math.cos(T * 1.1) * 4}deg) scale(${0.85 + 0.2 * a})`, transformStyle: 'preserve-3d' }}><Extrude text="Hallo" size={230} layers={18} step={4} /></div>
        </div>
        <div style={{ position: 'absolute', left: 540 + (613 - f.cx) * K * f.z, top: 540 + PHo / 2 + (974 - f.cy) * K * f.z, width: 0, height: 0 }}>
          {waves.map((p, k) => p < 0 ? null : <div key={k} style={{ position: 'absolute', width: 520, height: 520, marginLeft: -260, marginTop: -260, borderRadius: '50%', border: `${6 * (1 - p) + 2}px solid rgba(255,214,120,${0.85 * (1 - p)})`, transform: `scale(${0.12 + p * 1.05})`, boxShadow: `0 0 36px rgba(139,92,246,${0.7 * (1 - p)})` }} />)}
        </div>
      </>
    );
  }
  return <div style={{ opacity: vis }}>{label}{extra}</div>;
};

/* ---------- Intro: HALLO! ---------- */
const Intro: React.FC<{ T: number }> = ({ T }) => {
  const word = INTRO.word.split('');
  const group = 1 - seg(T, 1.5, 1.7);
  return (
    <div style={{ position: 'absolute', inset: 0, opacity: group, perspective: 1500, perspectiveOrigin: '50% 45%' }}>
      <div style={{ position: 'absolute', left: 0, right: 0, top: 640, display: 'flex', justifyContent: 'center', transformStyle: 'preserve-3d', transform: `rotateY(${-8 + T * 9}deg) rotateX(${-10 + seg(T, 0, 1.2) * 4}deg)` }}>
        {word.map((ch, i) => {
          const a = seg(T, 0.05 + i * 0.09, 0.8 + i * 0.09, BACK), rush = seg(T, 0.95 + i * 0.04, 1.6 + i * 0.04, Easing.in(Easing.cubic));
          const side = i % 2 ? 1 : -1;
          return (
            <div key={i} style={{ transformStyle: 'preserve-3d', opacity: a * (1 - seg(rush, 0.7, 1)), filter: `blur(${rush * 22 + (1 - a) * 14}px)`, transform: `translate3d(${side * (1 - a) * 500 + side * rush * 220}px, ${(1 - a) * 260 - rush * 200}px, ${-2600 * (1 - a) + 2700 * rush}px) rotateY(${side * 100 * (1 - a)}deg) rotateZ(${side * rush * 30}deg)`, margin: '0 2px' }}>
              <Extrude text={ch} size={228} layers={22} step={6} />
            </div>
          );
        })}
      </div>
      <div style={{ position: 'absolute', left: 0, right: 0, top: 760, height: 8, margin: '0 auto', width: 1000, background: 'linear-gradient(90deg, transparent, rgba(255,230,160,.95), transparent)', filter: 'blur(3px)', opacity: seg(T, 0.6, 0.9) * (1 - seg(T, 1.3, 1.7)), transform: `scaleX(${seg(T, 0.6, 1.5)})` }} />
    </div>
  );
};

/* Oldingi plan bokeh (DOF): katta xira oltin doiralar, parallaks */
const Bokeh: React.FC<{ T: number }> = ({ T }) => {
  const b = useMemo(() => { const r = rng(99); return Array.from({ length: 9 }, () => ({ x: r() * 1080, y: r() * 1920, s: 90 + r() * 170, v: 25 + r() * 45, ph: r() * 6, o: 0.05 + r() * 0.06 })); }, []);
  return <>{b.map((o, i) => <div key={i} style={{ position: 'absolute', left: o.x + Math.sin(T * 0.5 + o.ph) * 60, top: ((o.y - T * o.v) % 2200 + 2200) % 2200 - 140, width: o.s, height: o.s, borderRadius: '50%', background: `radial-gradient(circle, rgba(255,214,120,${o.o * 1.6}), rgba(255,201,60,${o.o}) 55%, transparent 70%)`, filter: 'blur(14px)' }} />)}</>;
};

/* ---------- Final ---------- */
const FanC: React.FC<{ t: number; T: number }> = ({ t, T }) => {
  const imgs = ['screens/bosh.png', 'screens/grammatika.png', 'screens/yutuqlar.png', 'screens/lugat.png'];
  return <>{imgs.map((src, i) => { const p = seg(t, 0.2 + i * 0.12, 1.2 + i * 0.12); const ang = (i - 1.5) * 14 + Math.sin(T * 0.8 + i) * 2; return (
    <div key={i} style={{ position: 'absolute', left: 540 - 140 + (i - 1.5) * 225 * p, top: 1470 + Math.abs(i - 1.5) * 40 + (1 - p) * 300, width: 280, height: 620, opacity: 0.5 * p, transform: `perspective(1600px) rotateY(${(i - 1.5) * -18}deg) rotateZ(${ang}deg)`, filter: 'blur(2px)' }}><Img src={staticFile(src)} style={{ width: 280, height: 620 }} /></div>); })}</>;
};
const Final: React.FC<{ T: number }> = ({ T }) => {
  const tf = T - FINAL.from - 0.4;
  const wm = 'LERNIFY'.split('');
  const sheen = seg(tf, 1.9, 2.8, IO);
  return (
    <>
      <FanC t={tf} T={T} />
      <div style={{ position: 'absolute', left: 0, right: 0, top: 210, display: 'flex', justifyContent: 'center' }}><LogoNew t={tf} T={T} markW={330} /></div>
      <Headline text={FINAL.tag} t={tf - 1.0} dur={99} top={780} size={60} />
      <div style={{ position: 'absolute', left: 0, right: 0, top: 960, display: 'flex', justifyContent: 'center', opacity: seg(tf, 1.6, 2.1), transform: `translateY(${(1 - seg(tf, 1.6, 2.1)) * 30}px) scale(${0.9 + 0.1 * seg(tf, 1.6, 2.2, BACK)})` }}>
        <div style={{ position: 'relative', overflow: 'hidden', fontFamily: FONT, fontWeight: 700, fontSize: 56, letterSpacing: 14, paddingLeft: 14, color: GOLD2, padding: '14px 52px 18px 66px', borderRadius: 18, border: `3px solid ${GOLD}`, background: 'rgba(60,25,140,.5)', boxShadow: `0 0 ${30 + 14 * Math.sin(T * 3)}px rgba(255,201,60,.55)` }}>
          {FINAL.soon}
          <div style={{ position: 'absolute', top: 0, bottom: 0, width: 120, left: `${-20 + sheen * 130}%`, background: 'linear-gradient(100deg, transparent, rgba(255,255,255,.5), transparent)', transform: 'skewX(-18deg)' }} />
        </div>
      </div>
      <div style={{ position: 'absolute', left: 0, right: 0, top: 1110, display: 'flex', justifyContent: 'center', opacity: seg(tf, 2.0, 2.5), transform: `translateY(${(1 - seg(tf, 2.0, 2.5)) * 40}px)` }}>
        <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: 62, color: DEEP, background: `linear-gradient(135deg, ${GOLD2}, ${GOLD} 55%, #F2A20F)`, padding: '18px 56px 22px', borderRadius: 999, boxShadow: `0 0 ${40 + 20 * Math.sin(T * 3)}px rgba(255,201,60,.65), 0 14px 40px rgba(0,0,0,.4)` }}>{FINAL.handle}</div>
      </div>
      <div style={{ position: 'absolute', left: 0, right: 0, top: 1260, textAlign: 'center', fontFamily: FONT, fontWeight: 700, fontSize: 52, color: '#fff', opacity: seg(tf, 2.5, 3.0), textShadow: '0 4px 30px rgba(10,4,40,.7)' }}>{FINAL.follow}</div>
    </>
  );
};

/* ---------- Asosiy kompozitsiya ---------- */
const Scene: React.FC = () => {
  const frame = useCurrentFrame(); const T = frame / 30;
  const sway = Math.sin(T * 0.7) * 0.5;
  const logoT = T - 1.35, logoOut = seg(T, 2.5, 3.05, IO);
  return (
    <AbsoluteFill style={{ background: DEEP, overflow: 'hidden' }}>
      <Background T={T} />
      <div style={{ position: 'absolute', inset: 0, transform: `rotate(${sway}deg) scale(${1 + 0.01 * T / 23 + Math.sin(T * 0.5) * 0.004})` }}>
        {T < 3.4 && (
          <>
            <Intro T={T} />
            {T > 1.3 && <div style={{ position: 'absolute', left: 0, right: 0, top: 400, display: 'flex', justifyContent: 'center', opacity: 1 - logoOut, transform: `translateY(${-logoOut * 120}px) scale(${1 + logoOut * 0.25})` }}><LogoNew t={logoT} T={T} markW={360} /></div>}
            {T > 1.4 && <Headline text={INTRO.sub} t={T - 1.45} dur={3.0 - 1.45} top={1090} size={84} />}
            <div style={{ position: 'absolute', left: 0, right: 0, top: 600, height: 6, margin: '0 auto', width: 1100, background: 'linear-gradient(90deg, transparent, rgba(255,235,170,.95), transparent)', filter: 'blur(3px)', opacity: seg(T, 1.4, 1.6) * (1 - seg(T, 1.6, 2.2)), transform: `scaleX(${0.2 + seg(T, 1.4, 2.0) * 1.2})` }} />
          </>
        )}
        {CSCENES.map((s) => (T >= s.from - 0.05 && T <= s.to + 0.9 ? <PhoneC key={s.id} s={s} T={T} /> : null))}
        {T >= 3 && T < 19.9 && <div style={{ position: 'absolute', left: 0, right: 0, top: 0, height: 600, background: 'linear-gradient(180deg, rgba(13,5,38,.96) 0, rgba(13,5,38,.9) 360px, rgba(13,5,38,0) 600px)', opacity: seg(T, 3, 3.3) * (1 - seg(T, 19.2, 19.7)) }} />}
        {CSCENES.map((s) => (T >= s.from && T < s.to ? <Headline key={s.id} text={s.text} t={T - s.from} dur={s.to - s.from} top={250} size={s.text.length > 36 ? 66 : 88} /> : null))}
        {CSCENES.map((s) => (T >= s.from - 0.05 && T <= s.to + 0.2 ? <Hud key={s.id} s={s} T={T} /> : null))}
        {T >= FINAL.from + 0.4 && <Final T={T} />}
      </div>
      <Bokeh T={T} />
      {[3, 6.6, 10.2, 13.8, 19].map((a) => <Streak key={a} frame={frame} at={a} />)}
      <div style={{ position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at 50% 48%, rgba(0,0,0,0) 50%, rgba(4,2,16,.5) 100%)' }} />
      <div style={{ position: 'absolute', inset: 0, background: '#000', opacity: 1 - seg(T, 0, 0.3, IO) }} />
    </AbsoluteFill>
  );
};
const BLUR_WINDOWS: [number, number][] = [[0, 2.4], [2.7, 4.6], [6.3, 7.8], [9.9, 11.4], [13.5, 15.0], [18.6, 20.4]]; // tez harakat paytlari; statik fokus paytida blur yo'q (aniqlik)
const inBlur = (T: number) => BLUR_WINDOWS.some(([a, b]) => T >= a && T <= b);
export const Cinema: React.FC<{ blur?: number }> = ({ blur = 0 }) => {
  const frame = useCurrentFrame();
  const [handle] = useState(() => delayRender('fonts')); const [ready, setReady] = useState(false);
  useEffect(() => { Promise.all([document.fonts.load('700 60px Geist', 'Nemis o‘rganmoqchimisiz? — @lernify.app ‘ ’ HALLO! LERNIFY'), document.fonts.load('700 60px Geist', 'ʻabc')]).then(() => document.fonts.ready).catch(() => {}).then(() => { setReady(true); continueRender(handle); }); }, [handle]);
  const body = <Scene />;
  return <AbsoluteFill><style>{FONT_CSS}</style>{ready && (blur > 0 && inBlur(frame / 30) ? <CameraMotionBlur samples={blur} shutterAngle={180}>{body}</CameraMotionBlur> : body)}</AbsoluteFill>;
};
