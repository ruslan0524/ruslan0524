import React, { useEffect, useMemo, useState } from 'react';
import { AbsoluteFill, Easing, Img, continueRender, delayRender, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { GEIST_LATIN, GEIST_LATIN_EXT } from './fontData';
import { FAN, FPS, HANDLE, SCENES, Scene, Rect } from './timeline';

export const GOLD = '#FFC93C', GOLD2 = '#FFE49A', VIOLET = '#8B5CF6', DEEP = '#0B0620';
export const FONT = 'Geist, "Noto Sans", sans-serif';
export const FONT_CSS = `
@font-face{font-family:Geist;font-weight:600 700;font-display:block;src:url(${GEIST_LATIN_EXT}) format("woff2");unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF}
@font-face{font-family:Geist;font-weight:600 700;font-display:block;src:url(${GEIST_LATIN}) format("woff2");unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}`;

export const OUT = Easing.bezier(0.22, 1, 0.36, 1), IO = Easing.bezier(0.65, 0, 0.35, 1);
export const seg = (v: number, a: number, b: number, e: (t: number) => number = OUT) => interpolate(v, [a, b], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: e });
export const rng = (seed: number) => () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

/* ---------- Fon: gradient, parallaks yorug'lik dog'lari, oltin changlar ---------- */
export const Background: React.FC<{ T: number }> = ({ T }) => {
  const orbs = useMemo(() => { const r = rng(7); return Array.from({ length: 7 }, (_, i) => ({ x: r() * 1080, y: r() * 1920, s: 420 + r() * 520, k: 0.4 + r() * 1.4, c: i % 3 === 0 ? '#6C3BD6' : i % 3 === 1 ? '#4B1FA8' : '#9B6CFF', ph: r() * 6 })); }, []);
  const dust = useMemo(() => { const r = rng(21); return Array.from({ length: 52 }, () => ({ x: r() * 1080, y: r() * 2100, v: 18 + r() * 60, s: 3 + r() * 6, ph: r() * 6, o: 0.35 + r() * 0.55, z: r() })); }, []);
  return (
    <AbsoluteFill style={{ background: `linear-gradient(165deg, ${DEEP} 0%, #1B0B45 38%, #34167F 72%, #4B1FA8 100%)` }}>
      {orbs.map((o, i) => (
        <div key={i} style={{ position: 'absolute', left: o.x - o.s / 2 + Math.sin(T * 0.35 * o.k + o.ph) * 90 * o.k - T * 14 * o.k, top: o.y - o.s / 2 + Math.cos(T * 0.3 * o.k + o.ph) * 120 * o.k, width: o.s, height: o.s, borderRadius: '50%', background: `radial-gradient(circle, ${o.c}66 0%, ${o.c}00 68%)`, filter: 'blur(8px)' }} />
      ))}
      <div style={{ position: 'absolute', left: -200, top: 0, width: 1500, height: 1920, background: `conic-gradient(from ${T * 8}deg at 50% 34%, transparent 0deg, rgba(255,201,60,.06) 12deg, transparent 28deg, rgba(139,92,246,.10) 70deg, transparent 100deg, rgba(255,201,60,.05) 190deg, transparent 220deg)`, mixBlendMode: 'screen' }} />
      {dust.map((d, i) => {
        const y = ((d.y - T * d.v * (0.6 + d.z)) % 2100 + 2100) % 2100 - 90;
        const tw = 0.5 + 0.5 * Math.sin(T * 2.2 + d.ph);
        return <div key={i} style={{ position: 'absolute', left: d.x + Math.sin(T * 0.6 + d.ph) * 18, top: y, width: d.s, height: d.s, borderRadius: '50%', background: GOLD2, opacity: d.o * tw, boxShadow: `0 0 ${d.s * 3}px ${GOLD}`, filter: d.z > 0.7 ? 'blur(1.5px)' : undefined }} />;
      })}
      <div style={{ position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 45%, rgba(5,2,18,.55) 100%)' }} />
    </AbsoluteFill>
  );
};

/* ---------- Matn: so'zma-so'z chiqish (mask + blur), oltin urg'u ---------- */
const parse = (s: string) => { const out: { w: string; gold: boolean }[] = []; let gold = false; let cur = ''; const push = () => { if (cur) out.push({ w: cur, gold }); cur = ''; }; for (const ch of s) { if (ch === '[') { push(); gold = true; } else if (ch === ']') { push(); gold = false; } else if (ch === ' ') push(); else cur += ch; } push(); return out; };
export const Headline: React.FC<{ text: string; t: number; dur: number; top: number; size?: number }> = ({ text, t, dur, top, size = 88 }) => {
  const words = parse(text);
  const out = seg(t, dur - 0.45, dur - 0.1, IO);
  return (
    <div style={{ position: 'absolute', left: 70, right: 70, top, display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: `0 ${size * 0.26}px`, fontFamily: FONT, fontWeight: 700, fontSize: size, lineHeight: 1.12, textAlign: 'center', opacity: 1 - out, transform: `translateY(${-out * 30}px)` }}>
      {words.map((w, i) => {
        const p = seg(t, 0.12 + i * 0.1, 0.12 + i * 0.1 + 0.65);
        return (
          <span key={i} style={{ display: 'inline-block', overflow: 'hidden', paddingBottom: 12, marginBottom: -12 }}>
            <span style={{ display: 'inline-block', transform: `translateY(${(1 - p) * 110}%) rotate(${(1 - p) * 4}deg)`, opacity: p, filter: `blur(${(1 - p) * 10}px)`,
              ...(w.gold ? { background: `linear-gradient(180deg, ${GOLD2}, ${GOLD} 60%, #F2A20F)`, WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', filter: `blur(${(1 - p) * 10}px) drop-shadow(0 0 22px rgba(255,201,60,.45))` } : { color: '#fff', textShadow: '0 4px 30px rgba(10,4,40,.6)' }) }}>{w.w}</span>
          </span>
        );
      })}
    </div>
  );
};

/* ---------- Telefon: skrinshot (o'zgartirilmagan) + yumshoq 3D chuqurlik ---------- */
export const PW = 620, PH = Math.round(PW * 2010 / 908), K = PW / 454;
const Frame: React.FC<{ rect: Rect; T: number; a: number }> = ({ rect, T, a }) => {
  const pulse = 0.5 + 0.5 * Math.sin(T * 6);
  return (
    <div style={{ position: 'absolute', left: rect.x * K - 8, top: rect.y * K - 8, width: rect.w * K + 16, height: rect.h * K + 16, borderRadius: 26, opacity: a, transform: `scale(${0.94 + 0.06 * a})`,
      border: `4px solid ${GOLD}`, background: 'rgba(255,201,60,.13)', boxShadow: `0 0 ${28 + pulse * 26}px rgba(255,201,60,${0.55 + pulse * 0.25}), inset 0 0 26px rgba(255,201,60,.25)` }} />
  );
};
const Phone: React.FC<{ img: string; scene: Scene; frame: number; T: number }> = ({ img, scene, frame, T }) => {
  const t = frame / FPS - scene.from; // sahnaga nisbatan soniya
  const dur = scene.to - scene.from;
  const inn = seg(t, 0, 0.95), out = seg(t, dur, dur + 0.8, IO);
  const z = scene.zoom; const zk = z ? 1 + (z.to - 1) * seg(t, 0, dur + 0.6, Easing.inOut(Easing.quad)) : 1;
  const rotY = interpolate(inn, [0, 1], [-38, -13]) + Math.sin(T * 0.9) * 2.2 + out * 40;
  const rotX = 5 + Math.cos(T * 0.7) * 1.4;
  const x = interpolate(inn, [0, 1], [640, 0]) - out * 760;
  const y = Math.sin(T * 1.3 + scene.from) * 12 + (1 - inn) * 60;
  const op = inn * (1 - out);
  const sweep = seg(t, 0.6, 2.0, IO);
  const layers = [-6, -12, -18, -24];
  return (
    <div style={{ position: 'absolute', left: 540 - PW / 2, top: 600, width: PW, height: PH, opacity: op, perspective: 2300, perspectiveOrigin: '50% 30%' }}>
      <div style={{ position: 'absolute', inset: 0, transformStyle: 'preserve-3d', transform: `translate(${x}px, ${y}px) rotateY(${rotY}deg) rotateX(${rotX}deg) rotateZ(-1.2deg) scale(${zk})`, transformOrigin: `${z?.ox ?? 50}% ${z?.oy ?? 40}%` }}>
        <div style={{ position: 'absolute', left: -140, right: -140, top: 80, bottom: 80, transform: 'translateZ(-160px)', background: 'radial-gradient(ellipse, rgba(139,92,246,.55) 0%, rgba(139,92,246,0) 66%)', filter: 'blur(30px)' }} />
        <div style={{ position: 'absolute', left: 40, right: 40, bottom: -40, height: 90, transform: 'translateZ(-60px)', background: 'radial-gradient(ellipse, rgba(0,0,0,.55), rgba(0,0,0,0) 70%)', filter: 'blur(18px)' }} />
        {layers.map((zz, i) => <Img key={i} src={staticFile(img)} style={{ position: 'absolute', inset: 0, width: PW, height: PH, transform: `translateZ(${zz}px)`, filter: 'brightness(.22) saturate(1.4) hue-rotate(-8deg)' }} />)}
        <div style={{ position: 'absolute', inset: 0, boxShadow: '0 0 70px rgba(139,92,246,.55)', borderRadius: 66, transform: 'translateZ(-2px)' }} />
        <Img src={staticFile(img)} style={{ position: 'absolute', inset: 0, width: PW, height: PH }} />
        {/* oynadagi yaltirash */}
        <div style={{ position: 'absolute', inset: 0, borderRadius: 66, overflow: 'hidden', transform: 'translateZ(1px)', pointerEvents: 'none' }}>
          <div style={{ position: 'absolute', top: 0, bottom: 0, width: '40%', left: `${-60 + sweep * 170}%`, background: 'linear-gradient(100deg, transparent, rgba(255,255,255,.20), transparent)', transform: 'skewX(-14deg)' }} />
        </div>
        <div style={{ position: 'absolute', inset: 0, transform: 'translateZ(3px)' }}>
          {scene.hl?.map((h, i) => <Frame key={i} rect={h} T={T} a={seg(t, h.t0, h.t0 + 0.4) * (1 - seg(t, h.t1 - 0.3, h.t1))} />)}
          {scene.seq && (() => {
            const { rects, t0, step } = scene.seq; const idx = Math.min(rects.length - 1, Math.max(0, Math.floor((t - t0) / step)));
            const prev = rects[Math.max(0, idx - 1)], cur = rects[idx]; const m = idx === 0 ? 1 : seg(t - t0 - idx * step, 0, 0.35, IO);
            const r: Rect = { x: prev.x + (cur.x - prev.x) * m, y: cur.y, w: prev.w + (cur.w - prev.w) * m, h: cur.h };
            return <Frame rect={r} T={T} a={seg(t, t0 - 0.1, t0 + 0.3)} />;
          })()}
        </div>
      </div>
    </div>
  );
};

/* ---------- Logotip (skrinshotdagi haqiqiy belgi) + "Lernify" yozuvi ---------- */
export const Logo: React.FC<{ t: number; size: number; T: number; withWord?: boolean }> = ({ t, size, T, withWord = true }) => {
  const s = spring({ frame: t * FPS, fps: FPS, config: { damping: 11, stiffness: 90, mass: 0.9 } });
  const blur = (1 - seg(t, 0, 0.7)) * 26;
  const ring = seg(t, 0.15, 1.5);
  const glow = 0.6 + 0.4 * Math.sin(T * 2.2);
  return (
    <div style={{ position: 'relative', display: 'flex', flexDirection: 'column', alignItems: 'center', transform: `scale(${0.45 + 0.55 * s})`, opacity: seg(t, 0, 0.35), filter: `blur(${blur}px)` }}>
      <div style={{ position: 'absolute', top: size / 2 - 330, left: '50%', width: 660, height: 660, marginLeft: -330, borderRadius: '50%', border: `4px solid rgba(255,201,60,${0.7 * (1 - ring)})`, transform: `scale(${0.3 + ring * 1.5})` }} />
      <div style={{ position: 'absolute', top: size / 2 - 260, left: '50%', width: 520, height: 520, marginLeft: -260, borderRadius: '50%', background: `radial-gradient(circle, rgba(139,92,246,${0.65 * glow}) 0%, rgba(139,92,246,0) 68%)` }} />
      <Img src={staticFile('brand/logo.png')} style={{ position: 'relative', width: size, height: size, borderRadius: size * 0.24, boxShadow: `0 0 ${60 * glow}px rgba(139,92,246,.9), 0 20px 60px rgba(0,0,0,.5)` }} />
      {withWord && <div style={{ position: 'relative', marginTop: 26, fontFamily: FONT, fontWeight: 700, fontSize: size * 0.42, letterSpacing: 1, color: '#fff', textShadow: '0 4px 30px rgba(10,4,40,.7)' }}>Lernify</div>}
    </div>
  );
};

/* ---------- Oltin yorug'lik chizig'i (sahna o'tishlarida) ---------- */
export const Streak: React.FC<{ frame: number; at: number }> = ({ frame, at }) => {
  const p = seg(frame / FPS, at - 0.05, at + 0.7, IO);
  if (p <= 0 || p >= 1) return null;
  return <div style={{ position: 'absolute', top: -100, bottom: -100, width: 520, left: -600 + p * 2300, transform: 'skewX(-16deg)', background: 'linear-gradient(90deg, transparent, rgba(255,214,120,.30), rgba(255,255,255,.22), rgba(255,214,120,.30), transparent)', mixBlendMode: 'screen', filter: 'blur(6px)' }} />;
};

/* ---------- Yakuniy ekran: telefonlar yelpig'ichi ---------- */
const Fan: React.FC<{ t: number; T: number }> = ({ t, T }) => (
  <>
    {FAN.map((src, i) => {
      const p = seg(t, 0.1 + i * 0.12, 1.1 + i * 0.12);
      const ang = (i - 1.5) * 15, dx = (i - 1.5) * 235;
      return (
        <div key={i} style={{ position: 'absolute', left: 540 - 150 + dx * p, top: 1200 + Math.abs(i - 1.5) * 50 + Math.sin(T * 1.2 + i) * 14 + (1 - p) * 300, width: 300, height: 664, opacity: 0.62 * p, transform: `perspective(1800px) rotateY(${(i - 1.5) * -18}deg) rotateZ(${ang}deg)`, filter: 'blur(1.5px) saturate(1.1)' }}>
          <Img src={staticFile(src)} style={{ width: 300, height: 664 }} />
        </div>
      );
    })}
  </>
);

export const Lernify: React.FC = () => {
  const frame = useCurrentFrame(); const { height } = useVideoConfig();
  const T = frame / FPS;
  const [handle] = useState(() => delayRender('fonts')); const [ready, setReady] = useState(false);
  useEffect(() => { Promise.all([document.fonts.load('700 60px Geist', 'Nemis o‘rganmoqchimisiz? — @lernify.app ‘ ’'), document.fonts.load('700 60px Geist', 'ʻabc')]).then(() => document.fonts.ready).catch(() => {}).then(() => { setReady(true); continueRender(handle); }); }, [handle]);
  const sc = (id: string) => SCENES.find((s) => s.id === id)!;
  const logoS = sc('logo'), fin = sc('final');
  const tl = T - logoS.from, tf = T - fin.from;
  const logoOut = seg(tl, 2.55, 3.1, IO);
  return (
    <AbsoluteFill style={{ background: DEEP, overflow: 'hidden' }}>
      <style>{FONT_CSS}</style>
      {ready && (
        <>
          <Background T={T} />
          {/* 1) Logotip + savol */}
          {T < 3.6 && (
            <>
              <div style={{ position: 'absolute', left: 0, right: 0, top: 520, display: 'flex', justifyContent: 'center', opacity: 1 - logoOut, transform: `translateY(${-logoOut * 120}px) scale(${1 + logoOut * 0.25})` }}><Logo t={tl} size={250} T={T} /></div>
              <Headline text={logoS.text} t={tl - 0.9} dur={logoS.to - logoS.from - 0.9} top={1120} size={84} />
            </>
          )}
          {/* 2-5) Telefon sahnalari */}
          {SCENES.filter((s) => s.img).map((s) => (T >= s.from - 0.05 && T <= s.to + 0.85 ? <Phone key={s.id} img={s.img!} scene={s} frame={frame} T={T} /> : null))}
          {SCENES.filter((s) => s.img).map((s) => (T >= s.from && T < s.to ? <Headline key={s.id} text={s.text} t={T - s.from} dur={s.to - s.from} top={250} size={s.text.length > 36 ? 76 : 88} /> : null))}
          {/* 6) Yakun */}
          {T >= fin.from + 0.35 && (
            <>
              <Fan t={tf - 0.4} T={T} />
              <div style={{ position: 'absolute', left: 0, right: 0, top: 330, display: 'flex', justifyContent: 'center' }}><Logo t={tf - 0.4} size={260} T={T} withWord={false} /></div>
              <Headline text={fin.text} t={tf - 0.9} dur={99} top={690} size={92} />
              <div style={{ position: 'absolute', left: 0, right: 0, top: 960, display: 'flex', justifyContent: 'center', opacity: seg(tf, 1.7, 2.3), transform: `translateY(${(1 - seg(tf, 1.7, 2.3)) * 40}px)` }}>
                <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: 58, color: DEEP, background: `linear-gradient(135deg, ${GOLD2}, ${GOLD} 55%, #F2A20F)`, padding: '18px 54px 22px', borderRadius: 999, boxShadow: `0 0 ${40 + 20 * Math.sin(T * 3)}px rgba(255,201,60,.6), 0 14px 40px rgba(0,0,0,.4)` }}>{HANDLE}</div>
              </div>
            </>
          )}
          {T >= fin.from + 0.35 && <div style={{ position: 'absolute', left: 0, right: 0, bottom: 0, height: 420, background: `linear-gradient(180deg, rgba(11,6,32,0), rgba(11,6,32,.85))` }} />}
          {[3, 7, 11, 15, 19].map((a) => <Streak key={a} frame={frame} at={a} />)}
          <div style={{ position: 'absolute', inset: 0, background: '#000', opacity: seg(T, 0, 0.35, IO) < 1 ? 1 - seg(T, 0, 0.35, IO) : 0 }} />
        </>
      )}
    </AbsoluteFill>
  );
};
export const _h = (h: number) => h;
