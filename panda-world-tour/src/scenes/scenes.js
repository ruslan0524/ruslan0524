/* 5 ta sahna. Har biri (t, L) -> SVG; t = sahnaning o'z vaqti (soniya), T = umumiy vaqt */
(function (PW) {
  const f = PW.f, ease = PW.ease, seg = PW.seg;

  // Format bo'yicha joylashuv: 16:9 va 9:16 (Reels xavfsiz zonalari hisobga olingan)
  PW.layout = function (fmt) {
    if (fmt === '9x16') {
      const W = 1080, H = 1920;
      return { fmt, W, H, portrait: true, gy: 1280, ps: 1.28, px: W * 0.5, lm: { x: W * 0.5, base: 1215, h: 930 },
        map: { x: 56, y: 258, w: 420 }, cap: { left: 60, top: 1400, width: 840, size: 66 }, safeTop: 230, camel: { x: 0.8 * W, s: 1.0 } };
    }
    const W = 1920, H = 1080;
    return { fmt, W, H, portrait: false, gy: 868, ps: 1.0, px: W * 0.36, lm: { x: W * 0.7, base: 850, h: 640 },
      map: { x: W - 470, y: 56, w: 400 }, cap: { left: 160, top: 902, width: 1600, size: 62 }, safeTop: 0, camel: { x: 0.56 * W, s: 0.95 } };
  };

  // sahna boshiga kirish: chapdan yurib keladi
  function enter(t, L, dur = 1.3, from = 0.55) {
    const q = PW.easeOut(seg(t, 0, dur));
    return { dx: -(1 - q) * L.W * from, walk: q < 0.999 ? 1 : 0 };
  }

  const S = [];
  PW.sceneTimes = [0, 8, 17, 26, 35, 45];

  // ---------- 1. Jo'nash (bambuk o'rmoni) ----------
  S[0] = function (t, L, T) {
    const p = PW.panda, o = { x: L.px, y: L.gy, s: L.ps, t: T, mouth: 'smile', seed: 0.4 };
    const pack = seg(t, 0.5, 2.7);
    if (pack < 1) {
      o.item = { kind: 'bamboo', side: 'R' };
      o.armR = pack < 0.55 ? PW.lerp(52, 52, 1) : PW.lerp(52, 168, ease(seg(pack, 0.55, 0.95)));
      if (pack > 0.9) { o.item = null; o.armR = PW.lerp(168, 20, ease(seg(pack, 0.9, 1))); }
      o.bamboo = pack > 0.78 ? seg(pack, 0.78, 0.98) : 0;
      o.mouth = 'talk';
    } else { o.bamboo = 1; }
    // shlyapa tushadi
    const hs = seg(t, 2.9, 4.0);
    if (t < 2.9) o.hat = null; else o.hat = { y: -520 * (1 - PW.bounce(hs)), rot: (1 - PW.bounce(hs)) * 540 };
    if (t > 2.9 && t < 4.0) { o.mouth = 'o'; o.brow = 1; o.look = { x: 0, y: -1 }; }
    if (t >= 4.0) { o.mouth = t < 6.6 ? 'talk' : 'smile'; o.brow = 0.5; }
    if (t > 4.2) o.wave = seg(t, 4.2, 4.7);
    const gx = L.W;
    let s = PW.sky(L, 's1', [[0, '#cdeede'], [0.6, '#eaf8df'], [1, '#fff7d6']]);
    s += `<circle cx="${f(L.W * 0.2)}" cy="${f(L.portrait ? 360 : 190)}" r="${L.portrait ? 110 : 90}" fill="#fff3a8" opacity=".9"/>`;
    s += PW.clouds(L, T, 4, L.H * 0.12, L.H * 0.34, '#fff', 0.9, 11);
    s += PW.hills(L, L.gy - (L.portrait ? 300 : 230), 90, '#bfe5ad', 3, 1);
    const xs = L.portrait ? [70, 190, 330, 780, 900, 1010] : [60, 150, 250, 340, 1380, 1480, 1590, 1700, 1810];
    s += PW.bamboo(L, T, xs, L.gy - (L.portrait ? 1050 : 760), L.gy);
    s += PW.hills(L, L.gy - 60, 40, '#9fd48d', 5, 1);
    s += PW.ground(L, '#8fcf7a', '#6fb85f');
    s += PW.house(L.portrait ? 200 : 300, L.gy - 8, L.portrait ? 1.1 : 1.25);
    s += p(o);
    s += `<g>${[0, 1, 2, 3, 4, 5].map((i) => { const x = (i * 337 + 80) % L.W; return `<path d="M${x},${L.gy + 40 + (i % 3) * 14} q-6,-22 -2,-34 M${x},${L.gy + 40 + (i % 3) * 14} q6,-24 14,-30 M${x},${L.gy + 40 + (i % 3) * 14} q14,-10 22,-8" stroke="#4e9d3c" stroke-width="6" fill="none" stroke-linecap="round"/>`; }).join('')}</g>`;
    s += PW.miniMap(L, T, 4.3);
    return s;
  };

  // ---------- 2. Parij ----------
  S[1] = function (t, L, T) {
    const e = enter(t, L), o = { x: (L.portrait ? L.W * 0.33 : L.px) + e.dx, y: L.gy, s: L.ps, t: T, walk: e.walk, hat: { y: 0, rot: 0 }, bamboo: 1, mouth: 'smile', seed: 1.1 };
    o.item = { kind: 'croissant', side: 'L', pop: seg(t, 0.2, 0.8) };
    o.armL = 58;
    const lift = seg(t, 2.4, 3.2) * (1 - seg(t, 4.6, 5.2));
    o.camLift = ease(lift);
    const fl = seg(t, 3.9, 4.35);
    o.flash = fl > 0 && fl < 1 ? 1 - fl : 0;
    if (t > 3.3 && t < 4.9) { o.mouth = 'smile'; o.brow = 0.6; }
    if (t >= 4.9 && t < 7.0) { o.mouth = 'talk'; o.brow = 0.4; }
    if (t > 5.4) o.wave = 0.0;
    const gl = L.lm;
    let s = PW.sky(L, 's2', [[0, '#5b4b9a'], [0.38, '#d0679e'], [0.7, '#ffa36b'], [1, '#ffd98a']]);
    s += `<circle cx="${f(gl.x - (L.portrait ? 130 : 260))}" cy="${f(L.gy - (L.portrait ? 420 : 260))}" r="${L.portrait ? 140 : 120}" fill="#fff0b0" opacity=".95"/>`;
    s += PW.clouds(L, T, 5, L.H * 0.1, L.H * 0.42, '#ffd1c1', 0.85, 21);
    // uzoqdagi binolar
    let b = ''; const r = PW.rng(8);
    for (let i = 0; i < 16; i++) { const w = 70 + r() * 70, h = 90 + r() * 110, x = (i / 16) * (L.W + 100) - 40; b += `<rect x="${f(x)}" y="${f(L.gy - 30 - h)}" width="${f(w)}" height="${f(h + 40)}" fill="#7a4a6f" opacity=".75"/><path d="M${f(x - 6)},${f(L.gy - 30 - h)} L${f(x + w / 2)},${f(L.gy - 62 - h)} L${f(x + w + 6)},${f(L.gy - 30 - h)}Z" fill="#6a3d60" opacity=".75"/>`; }
    s += b;
    s += PW.eiffel(gl.x, gl.base, gl.h);
    s += PW.ground(L, '#b6a0d0', '#9a84bc');
    // yo'l toshlari
    s += `<g stroke="#8c76ab" stroke-width="3" opacity=".6">${Array.from({ length: 10 }, (_, i) => `<path d="M0,${f(L.gy + 30 + i * 28)} H${L.W}"/>`).join('')}</g>`;
    // chiroq
    const lx = L.portrait ? 120 : 330;
    s += `<g><rect x="${lx - 6}" y="${L.gy - 330}" width="12" height="340" fill="#3a2a46"/><path d="M${lx - 30},${L.gy - 330} q30,-50 60,0z" fill="#3a2a46"/><circle cx="${lx}" cy="${L.gy - 350}" r="16" fill="#ffe28a"/></g>`;
    s += PW.panda(o);
    s += PW.miniMap(L, T, 4.3);
    // chaqnash ekran bo'ylab
    if (o.flash > 0) s += `<rect width="${L.W}" height="${L.H}" fill="#fff" opacity="${f(o.flash * 0.85)}"/>`;
    return s;
  };

  // ---------- 3. Giza ----------
  S[2] = function (t, L, T) {
    const e = enter(t, L), o = { x: (L.portrait ? L.W * 0.4 : L.px) + e.dx, y: L.gy, s: L.ps, t: T, walk: e.walk, hat: { y: 0, rot: 0 }, bamboo: 1, mouth: 'smile', seed: 2.3 };
    o.glasses = seg(t, 1.3, 1.9);
    const wipe = seg(t, 3.4, 3.8) * (1 - seg(t, 5.6, 6.0));
    if (wipe > 0) { o.armR = PW.lerp(16, 128 + Math.sin(t * 9) * 16, ease(wipe)); o.mouth = 'o'; o.brow = -0.6; }
    else { o.mouth = t > 6.1 ? 'smile' : (t > 2 ? 'talk' : 'smile'); o.brow = t > 2 ? -0.4 : 0.2; }
    if (t > 6.1) o.wave = seg(t, 6.1, 6.5) * 0.0;
    const gl = L.lm;
    let s = PW.sky(L, 's3', [[0, '#69c0e8'], [0.45, '#ffe7a8'], [1, '#ffc15e']]);
    s += `<circle cx="${f(L.W * (L.portrait ? 0.78 : 0.82))}" cy="${f(L.H * (L.portrait ? 0.18 : 0.2))}" r="${L.portrait ? 150 : 130}" fill="#fff5c0"/><circle cx="${f(L.W * (L.portrait ? 0.78 : 0.82))}" cy="${f(L.H * (L.portrait ? 0.18 : 0.2))}" r="${(L.portrait ? 150 : 130) + 28 + Math.sin(T * 3) * 6}" fill="#fff5c0" opacity=".3"/>`;
    s += PW.clouds(L, T, 3, L.H * 0.1, L.H * 0.3, '#fff', 0.8, 31);
    s += PW.hills(L, L.gy - 120, 50, '#f2c571', 9, 1);
    s += PW.pyramids(gl.x, gl.base - 30, gl.h * 0.7);
    s += PW.hills(L, L.gy - 20, 60, '#efbb5f', 13, 1);
    s += PW.ground(L, '#f2c36a', '#e5a84a');
    s += `<path d="M0,${f(L.gy + 90)} q${f(L.W * 0.25)},-40 ${f(L.W * 0.5)},0 t${f(L.W * 0.5)},0" stroke="#d99a3f" stroke-width="5" fill="none" opacity=".6"/>`;
    const camX = L.portrait ? L.camel.x : L.camel.x;
    s += PW.camel(camX + (L.portrait ? 0 : 0) + (1 - PW.easeOut(seg(t, 0, 1.4))) * L.W * 0.5, L.gy + 6, L.camel.s * (L.portrait ? 0.95 : 1.0), T);
    s += PW.panda(o);
    // ter tomchilari
    if (t > 2.0 && t < 6.2) for (let i = 0; i < 3; i++) { const ph = ((T * 0.9 + i / 3) % 1), px = o.x + (i - 1) * 90 * L.ps, py = L.gy - 470 * L.ps + ph * 110 * L.ps; s += `<path d="M${f(px)},${f(py - 18)} q-12,20 0,26 q12,-6 0,-26z" fill="#6ec6f0" stroke="${PW.OUT}" stroke-width="3" opacity="${f(1 - ph)}"/>`; }
    s += PW.miniMap(L, T, 0.1);
    return s;
  };

  // ---------- 4. Yaponiya ----------
  S[3] = function (t, L, T) {
    const e = enter(t, L), o = { x: (L.portrait ? L.W * 0.33 : L.px) + e.dx, y: L.gy, s: L.ps, t: T, walk: e.walk, hat: { y: 0, rot: 0 }, bamboo: 1, mouth: 'smile', seed: 3.7 };
    const bowl = seg(t, 1.3, 1.9);
    const eatT = ((t - 2.3) % 1.9 + 1.9) % 1.9;           // takrorlanuvchi tsikl
    let reach = 0;
    if (t > 2.3) reach = eatT < 0.55 ? ease(eatT / 0.55) : eatT < 1.25 ? 1 : eatT < 1.7 ? 1 - ease((eatT - 1.25) / 0.45) : 0;
    o.armR = PW.lerp(36, 150, reach);
    o.armL = 40;
    o.mouth = t < 2.3 ? 'smile' : (reach > 0.8 ? 'chew' : (t > 2.3 ? 'smile' : 'smile'));
    o.brow = 0.6; o.look = { x: 0, y: t > 2.3 ? 0.4 : 0 };
    const gl = L.lm;
    let s = PW.sky(L, 's4', [[0, '#ffd9e6'], [0.5, '#fff0ee'], [1, '#e7f3ff']]);
    s += `<circle cx="${f(L.W * 0.18)}" cy="${f(L.H * (L.portrait ? 0.14 : 0.18))}" r="${L.portrait ? 90 : 80}" fill="#ff8a8a" opacity=".85"/>`;
    s += PW.clouds(L, T, 4, L.H * 0.08, L.H * 0.3, '#fff', 0.9, 41);
    s += PW.fuji(gl.x, gl.base - (L.portrait ? 120 : 20), gl.h * (L.portrait ? 0.78 : 0.82));
    s += PW.hills(L, L.gy - 40, 40, '#b5d99f', 17, 1);
    s += PW.ground(L, '#a6d58d', '#86c06f');
    s += PW.sakura(L.portrait ? 170 : 330, L.gy + 10, L.portrait ? 1.7 : 1.9, T, 5);
    s += PW.sakura(L.portrait ? L.W - 150 : L.W - 190, L.gy + 20, L.portrait ? 1.5 : 1.6, T, 9);
    s += PW.panda(o);
    // ramen kosasi (old qismda)
    const bx = o.x + 0, by = L.gy - 128 * L.ps;
    const sc = PW.easeBack(bowl) * L.ps;
    if (bowl > 0) {
      let b = `<g transform="translate(${f(bx)} ${f(by)}) scale(${f(sc)})">`;
      b += `<ellipse cx="0" cy="-8" rx="104" ry="24" fill="#f5c26b" stroke="${PW.OUT}" stroke-width="6"/>`;
      b += `<path d="M-104,-8 Q-96,92 0,96 Q96,92 104,-8Z" fill="#ef6a5a" stroke="${PW.OUT}" stroke-width="7"/><path d="M-90,30 H90" stroke="#fff" stroke-width="7" opacity=".7"/>`;
      b += `<g fill="none" stroke="#ffe08a" stroke-width="6" stroke-linecap="round"><path d="M-70,-10 q20,-14 40,0 t40,0 t40,0"/><path d="M-50,2 q20,-12 40,0 t40,0"/></g>`;
      b += `<circle cx="-34" cy="-16" r="20" fill="#fff" stroke="${PW.OUT}" stroke-width="5"/><circle cx="-34" cy="-16" r="9" fill="#ffb347"/><rect x="26" y="-30" width="34" height="14" rx="3" fill="#2f6a3a" stroke="${PW.OUT}" stroke-width="4"/>`;
      for (let i = 0; i < 3; i++) { const ph = (T * 0.8 + i / 3) % 1; b += `<path d="M${-40 + i * 40},${-26 - ph * 70} q12,-16 0,-30 q-12,-14 0,-30" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round" opacity="${f(0.85 * (1 - ph))}"/>`; }
      s += b + `</g>`;
      // yuqoriga ko'tarilgan tayoqchalar
      if (reach > 0.02) {
        const px = o.x + 92 * L.ps + Math.sin((150 * Math.PI) / 180) * 0, ang = (PW.lerp(36, 150, reach)) * Math.PI / 180;
        const ex = o.x + (92 + Math.sin(ang) * 84) * L.ps, ey = L.gy - (198 - Math.cos(ang) * 84) * L.ps * 1.0 - 0;
        const tipX = o.x + (reach > 0.9 ? 20 : 60) * L.ps, tipY = by - 30 * L.ps - reach * 150 * L.ps;
        s += `<g stroke="#a8693a" stroke-width="${f(8 * L.ps)}" stroke-linecap="round"><line x1="${f(ex)}" y1="${f(ey)}" x2="${f(tipX)}" y2="${f(tipY)}"/><line x1="${f(ex + 14 * L.ps)}" y1="${f(ey + 8 * L.ps)}" x2="${f(tipX + 10 * L.ps)}" y2="${f(tipY + 4 * L.ps)}"/></g>`;
        s += `<path d="M${f(tipX)},${f(tipY)} q${f(-6 * L.ps)},${f(34 * L.ps)} ${f(4 * L.ps)},${f(60 * L.ps)} M${f(tipX + 8 * L.ps)},${f(tipY + 3)} q${f(8 * L.ps)},${f(30 * L.ps)} ${f(-2 * L.ps)},${f(56 * L.ps)}" stroke="#ffe08a" stroke-width="${f(7 * L.ps)}" fill="none" stroke-linecap="round"/>`;
      }
    }
    // yurakchalar
    if (t > 4.6) for (let i = 0; i < 3; i++) { const ph = ((t - 4.6) * 0.6 + i / 3) % 1; s += `<path transform="translate(${f(o.x + (i - 1) * 90 * L.ps + 40)} ${f(L.gy - 500 * L.ps - ph * 120)}) scale(${f(0.9 + i * 0.1)})" d="M0,8 C-14,-6 -12,-18 0,-10 C12,-18 14,-6 0,8z" fill="#ff6b8a" opacity="${f(1 - ph)}"/>`; }
    s += PW.petals(L, T, 46, 77);
    s += PW.miniMap(L, T, 0.1);
    return s;
  };

  // ---------- 5. Samarqand va yakun ----------
  S[4] = function (t, L, T) {
    const e = enter(t, L), o = { x: (L.portrait ? L.W * 0.42 : L.px) + e.dx, y: L.gy, s: L.ps, t: T, walk: e.walk, hat: { y: 0, rot: 0 }, bamboo: 1, seed: 4.9 };
    o.item = { kind: 'bread', side: 'L', pop: seg(t, 0.4, 1.0) };
    o.armL = 52;
    if (t < 3.6) { o.mouth = 'o'; o.brow = 1; o.look = { x: 0.2, y: -1 }; }
    else if (t < 7.2) { o.mouth = 'talk'; o.brow = 0.6; o.wave = seg(t, 4.4, 4.9); }
    else { o.mouth = 'smile'; o.brow = 0.6; o.wave = 1; }
    const gl = L.lm;
    let s = PW.sky(L, 's5', [[0, '#0b1740'], [0.55, '#23306b'], [1, '#6d4f93']]);
    s += PW.stars(L, T, L.portrait ? 90 : 120, L.H * 0.5, 55);
    s += `<circle cx="${f(L.W * 0.82)}" cy="${f(L.H * (L.portrait ? 0.1 : 0.14))}" r="${L.portrait ? 62 : 54}" fill="#fff3c4"/><circle cx="${f(L.W * 0.82 + 20)}" cy="${f(L.H * (L.portrait ? 0.1 : 0.14) - 8)}" r="${L.portrait ? 56 : 48}" fill="#23306b"/>`;
    s += PW.hills(L, L.gy - 40, 30, '#3a3a78', 23, 1);
    s += PW.registan(gl.x, gl.base, gl.h, T);
    s += PW.ground(L, '#6b5a8f', '#4c3f72');
    s += `<g opacity=".35">${Array.from({ length: 8 }, (_, i) => `<path d="M${f(gl.x - 300 + i * 90)},${f(gl.base + 14)} v${f(40 + (i % 3) * 18)}" stroke="#ffd96a" stroke-width="5" stroke-linecap="round"/>`).join('')}</g>`;
    s += PW.panda(o);
    // yakuniy karta
    const k = PW.easeBack(seg(t, 5.2, 5.9));
    if (k > 0) {
      const cw = L.portrait ? 840 : 760, ch = L.portrait ? 250 : 230;
      const cx = L.portrait ? L.W / 2 : L.W * 0.7, cy = L.portrait ? 400 : 430;
      s += `<g transform="translate(${f(cx)} ${f(cy)}) scale(${f(k)})"><rect x="${-cw / 2}" y="${-ch / 2}" width="${cw}" height="${ch}" rx="40" fill="#fff" stroke="${PW.OUT}" stroke-width="8"/>`;
      s += `<text x="0" y="${f(-ch / 2 + 82)}" text-anchor="middle" font-family="Geist" font-weight="600" font-size="${L.portrait ? 68 : 62}" fill="#23202b">Obuna boʻling!</text>`;
      const bw = L.portrait ? 360 : 330, pulse = 1 + Math.sin(T * 6) * 0.025;
      s += `<g transform="translate(${f(-bw / 2 - 40)} ${f(ch / 2 - 88)}) scale(${f(pulse)})"><rect width="${bw}" height="84" rx="42" fill="#e5261f" stroke="${PW.OUT}" stroke-width="6"/><text x="${bw / 2}" y="57" text-anchor="middle" font-family="Geist" font-weight="600" font-size="38" fill="#fff">Subscribe</text></g>`;
      s += `<g transform="translate(${f(bw / 2 - 16)} ${f(ch / 2 - 46)}) rotate(${f(Math.sin(T * 8) * 14)})"><path d="M0,-30 q-24,4 -24,34 l-8,12 h64 l-8,-12 q0,-30 -24,-34z" fill="#ffd54a" stroke="${PW.OUT}" stroke-width="5" stroke-linejoin="round"/><circle cx="0" cy="34" r="8" fill="#ffd54a" stroke="${PW.OUT}" stroke-width="4"/></g>`;
      s += `</g>`;
      // Follow
      const fq = PW.easeBack(seg(t, 6.0, 6.6));
      if (fq > 0) s += `<g transform="translate(${f(cx)} ${f(cy + ch / 2 + 50)}) scale(${f(fq)})"><rect x="-190" y="-34" width="380" height="68" rx="34" fill="#7b4dff" stroke="${PW.OUT}" stroke-width="6"/><text x="0" y="14" text-anchor="middle" font-family="Geist" font-weight="600" font-size="36" fill="#fff">Follow  +</text></g>`;
    }
    if (!L.portrait) s += PW.miniMap(L, T, 0.1);
    return s;
  };

  PW.scenes = S;
})(window.PW);
