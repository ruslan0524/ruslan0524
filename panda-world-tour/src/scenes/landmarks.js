/* Mashhur joylar: Eyfel minorasi, piramidalar, tuya, Fuji, Registon, uy, bambuk */
(function (PW) {
  const f = PW.f, OUT = PW.OUT;

  PW.eiffel = (x, base, h, color = '#5a3552') => {
    const w = h * 0.26;
    let s = `<g>`;
    s += `<path fill-rule="evenodd" fill="${color}" d="M${f(x - w)},${f(base)} Q${f(x - w * 0.34)},${f(base - h * 0.36)} ${f(x - h * 0.034)},${f(base - h * 0.74)} L${f(x - h * 0.011)},${f(base - h)} L${f(x + h * 0.011)},${f(base - h)} L${f(x + h * 0.034)},${f(base - h * 0.74)} Q${f(x + w * 0.34)},${f(base - h * 0.36)} ${f(x + w)},${f(base)} L${f(x + w * 0.74)},${f(base)} Q${f(x)},${f(base - h * 0.3)} ${f(x - w * 0.74)},${f(base)}Z"/>`;
    s += `<rect x="${f(x - w * 0.72)}" y="${f(base - h * 0.37)}" width="${f(w * 1.44)}" height="${f(h * 0.028)}" fill="${color}"/>`;
    s += `<rect x="${f(x - w * 0.42)}" y="${f(base - h * 0.64)}" width="${f(w * 0.84)}" height="${f(h * 0.022)}" fill="${color}"/>`;
    s += `<rect x="${f(x - h * 0.03)}" y="${f(base - h * 0.78)}" width="${f(h * 0.06)}" height="${f(h * 0.02)}" fill="${color}"/>`;
    // panjara chiziqlari
    let lat = '';
    for (let i = 0; i < 6; i++) {
      const y1 = base - h * (0.02 + i * 0.055), y2 = base - h * (0.075 + i * 0.055), k = (1 - (i * 0.055) / 0.36) * w * 0.7 + 4;
      lat += `<path d="M${f(x - k)},${f(y1)} L${f(x + k * 0.8)},${f(y2)} M${f(x + k)},${f(y1)} L${f(x - k * 0.8)},${f(y2)}" stroke="#ffd7c2" stroke-width="2.4" opacity=".35"/>`;
    }
    return s + lat + `</g>`;
  };

  PW.pyramids = (x, base, h) => {
    const tri = (cx, bw, ph, c1, c2) =>
      `<path d="M${f(cx - bw / 2)},${f(base)} L${f(cx)},${f(base - ph)} L${f(cx)},${f(base)}Z" fill="${c1}"/>` +
      `<path d="M${f(cx + bw / 2)},${f(base)} L${f(cx)},${f(base - ph)} L${f(cx)},${f(base)}Z" fill="${c2}"/>` +
      `<path d="M${f(cx - bw / 2)},${f(base)} L${f(cx)},${f(base - ph)} L${f(cx + bw / 2)},${f(base)}Z" fill="none" stroke="${OUT}" stroke-width="5" stroke-linejoin="round"/>`;
    return tri(x + h * 0.62, h * 0.7, h * 0.52, '#f0c777', '#c98f3f') + tri(x - h * 0.55, h * 0.86, h * 0.62, '#f3cf86', '#d19a4a') + tri(x, h * 1.12, h * 0.82, '#f6d791', '#d6a04e');
  };

  PW.fuji = (x, base, h) => {
    const w = h * 1.6;
    return `<path d="M${f(x - w / 2)},${f(base)} Q${f(x - w * 0.18)},${f(base - h * 0.45)} ${f(x - h * 0.2)},${f(base - h * 0.96)} Q${f(x)},${f(base - h * 1.02)} ${f(x + h * 0.2)},${f(base - h * 0.96)} Q${f(x + w * 0.18)},${f(base - h * 0.45)} ${f(x + w / 2)},${f(base)}Z" fill="#7d93b8" stroke="${OUT}" stroke-width="6" stroke-linejoin="round"/>` +
      `<path d="M${f(x - h * 0.2)},${f(base - h * 0.96)} Q${f(x)},${f(base - h * 1.02)} ${f(x + h * 0.2)},${f(base - h * 0.96)} Q${f(x + h * 0.27)},${f(base - h * 0.78)} ${f(x + h * 0.3)},${f(base - h * 0.68)} L${f(x + h * 0.2)},${f(base - h * 0.74)} L${f(x + h * 0.1)},${f(base - h * 0.64)} L${f(x)},${f(base - h * 0.74)} L${f(x - h * 0.1)},${f(base - h * 0.62)} L${f(x - h * 0.2)},${f(base - h * 0.73)} L${f(x - h * 0.3)},${f(base - h * 0.68)} Q${f(x - h * 0.27)},${f(base - h * 0.78)} ${f(x - h * 0.2)},${f(base - h * 0.96)}Z" fill="#fff" stroke="${OUT}" stroke-width="4" stroke-linejoin="round"/>`;
  };

  PW.camel = (x, y, s, t) => {
    const bob = Math.sin(t * 2) * 3, nod = Math.sin(t * 1.6) * 4;
    return `<g transform="translate(${f(x)} ${f(y + bob)}) scale(${f(s)})" stroke="${OUT}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round">` +
      `<path d="M-60,-100 L-60,0 M-28,-100 L-28,0 M44,-100 L44,0 M74,-100 L74,0" stroke="#b9854a" stroke-width="22" fill="none"/>` +
      `<path d="M-90,-150 Q-70,-196 -42,-170 Q-22,-206 8,-168 Q40,-206 64,-160 Q100,-170 98,-130 Q96,-96 40,-92 L-70,-92 Q-100,-100 -90,-150Z" fill="#d9a35e"/>` +
      `<path d="M80,-150 Q104,-214 126,-228 Q150,-244 164,-224 Q170,-206 150,-200 Q134,-196 126,-182 Q116,-150 102,-130Z" fill="#d9a35e" transform="rotate(${f(nod * 0.4)} 100 -150)"/>` +
      `<circle cx="150" cy="-222" r="5" fill="${OUT}" stroke="none"/><path d="M140,-208 q12,6 22,-2" fill="none" stroke-width="4"/>` +
      `<path d="M-94,-140 q-18,10 -16,40" fill="none" stroke="#b9854a" stroke-width="10"/></g>`;
  };

  PW.dome = (cx, base, r, t, glow) => {
    let s = `<path d="M${f(cx - r)},${f(base)} Q${f(cx - r * 1.1)},${f(base - r * 1.15)} ${f(cx)},${f(base - r * 1.7)} Q${f(cx + r * 1.1)},${f(base - r * 1.15)} ${f(cx + r)},${f(base)}Z" fill="#17a3b5" stroke="${OUT}" stroke-width="5"/>`;
    for (let i = -3; i <= 3; i++) s += `<path d="M${f(cx + i * r * 0.27)},${f(base)} Q${f(cx + i * r * 0.34)},${f(base - r * 0.9)} ${f(cx)},${f(base - r * 1.68)}" stroke="#0b6f86" stroke-width="3.5" fill="none" opacity=".8"/>`;
    s += `<path d="M${f(cx - r * 0.7)},${f(base - r * 0.36)} Q${f(cx - r * 0.8)},${f(base - r * 0.9)} ${f(cx - r * 0.12)},${f(base - r * 1.5)}" stroke="#7de3ee" stroke-width="7" fill="none" opacity=".45" stroke-linecap="round"/>`;
    s += `<line x1="${f(cx)}" y1="${f(base - r * 1.7)}" x2="${f(cx)}" y2="${f(base - r * 1.95)}" stroke="#e6b94d" stroke-width="5"/><circle cx="${f(cx)}" cy="${f(base - r * 1.98)}" r="${f(r * 0.06)}" fill="#e6b94d"/>`;
    return s;
  };

  PW.registan = (x, base, h, t) => {
    const u = h / 10, sand = '#d9bd86', sand2 = '#c3a26a', tile = '#0f6f8f';
    let s = '';
    // yon madrasalar
    for (const sg of [-1, 1]) {
      const cx = x + sg * u * 5.2;
      s += PW.dome(cx + sg * u * 0.2, base - u * 3.9, u * 1.6, t);
      s += `<rect x="${f(cx - u * 2)}" y="${f(base - u * 4.2)}" width="${f(u * 4)}" height="${f(u * 4.2)}" fill="${sand}" stroke="${OUT}" stroke-width="5"/>`;
      for (const k of [0, 1]) s += `<path d="M${f(cx - u * 1.5 + k * u * 1.9)},${f(base)} L${f(cx - u * 1.5 + k * u * 1.9)},${f(base - u * 1.6)} Q${f(cx - u * 1.05 + k * u * 1.9)},${f(base - u * 2.3)} ${f(cx - u * 0.6 + k * u * 1.9)},${f(base - u * 1.6)} L${f(cx - u * 0.6 + k * u * 1.9)},${f(base)}Z" fill="${tile}" stroke="${OUT}" stroke-width="3"/>`;
      for (const k of [0, 1]) s += `<path d="M${f(cx - u * 1.5 + k * u * 1.9)},${f(base - u * 3.1)} h${f(u * 0.9)} v${f(u * 0.7)} h${f(-u * 0.9)}z" fill="#ffd96a" opacity="${f(0.55 + 0.35 * Math.sin(t * 2 + k))}"/>`;
      // minora
      const mx = x + sg * u * 7.9;
      s += `<rect x="${f(mx - u * 0.55)}" y="${f(base - u * 6.2)}" width="${f(u * 1.1)}" height="${f(u * 6.2)}" fill="${sand2}" stroke="${OUT}" stroke-width="5"/>`;
      for (let i = 0; i < 5; i++) s += `<rect x="${f(mx - u * 0.55)}" y="${f(base - u * (1.1 + i * 1.0))}" width="${f(u * 1.1)}" height="${f(u * 0.34)}" fill="${i % 2 ? tile : '#17a3b5'}"/>`;
      s += `<path d="M${f(mx - u * 0.75)},${f(base - u * 6.2)} Q${f(mx)},${f(base - u * 7.8)} ${f(mx + u * 0.75)},${f(base - u * 6.2)}Z" fill="#17a3b5" stroke="${OUT}" stroke-width="4"/>`;
    }
    // markaziy peshtoq
    s += `<rect x="${f(x - u * 3.3)}" y="${f(base - u * 7)}" width="${f(u * 6.6)}" height="${f(u * 7)}" fill="${sand}" stroke="${OUT}" stroke-width="6"/>`;
    s += `<path d="M${f(x - u * 2)},${f(base)} L${f(x - u * 2)},${f(base - u * 4)} Q${f(x)},${f(base - u * 7.2)} ${f(x + u * 2)},${f(base - u * 4)} L${f(x + u * 2)},${f(base)}Z" fill="#0b4f6c" stroke="${OUT}" stroke-width="5"/>`;
    s += `<path d="M${f(x - u * 1.3)},${f(base)} L${f(x - u * 1.3)},${f(base - u * 3.2)} Q${f(x)},${f(base - u * 5.2)} ${f(x + u * 1.3)},${f(base - u * 3.2)} L${f(x + u * 1.3)},${f(base)}Z" fill="#ffd96a" opacity="${f(0.5 + 0.2 * Math.sin(t * 2))}"/>`;
    for (let i = 0; i < 4; i++) s += `<path d="M${f(x - u * 3.1 + i * u * 1.65)},${f(base - u * 6.7)} l${f(u * 0.5)},${f(u * 0.5)} l${f(u * 0.5)},${f(-u * 0.5)} l${f(u * 0.5)},${f(u * 0.5)}" stroke="${tile}" stroke-width="5" fill="none"/>`;
    s += `<rect x="${f(x - u * 3.3)}" y="${f(base - u * 7.5)}" width="${f(u * 6.6)}" height="${f(u * 0.55)}" fill="${tile}" stroke="${OUT}" stroke-width="5"/>`;
    for (let i = 0; i < 10; i++) s += `<circle cx="${f(x - u * 3 + i * u * 0.66)}" cy="${f(base - u * 7.22)}" r="${f(u * 0.12)}" fill="#ffd96a"/>`;
    return s;
  };

  PW.bamboo = (L, t, xs, top, bottom) => {
    let s = '';
    xs.forEach((x, i) => {
      const sw = Math.sin(t * 0.9 + i * 1.7) * 9, wd = 24 + (i % 3) * 5, c = i % 2 ? '#62b24a' : '#74c35a';
      s += `<path d="M${f(x)},${f(bottom)} Q${f(x + sw * 0.4)},${f((top + bottom) / 2)} ${f(x + sw)},${f(top)}" stroke="${OUT}" stroke-width="${wd + 8}" fill="none" stroke-linecap="round" opacity=".92"/>`;
      s += `<path d="M${f(x)},${f(bottom)} Q${f(x + sw * 0.4)},${f((top + bottom) / 2)} ${f(x + sw)},${f(top)}" stroke="${c}" stroke-width="${wd}" fill="none" stroke-linecap="round"/>`;
      for (let k = 1; k < 7; k++) { const q = k / 7, px = x + sw * q * q * 1.0, py = bottom + (top - bottom) * q; s += `<line x1="${f(px - wd / 2 - 2)}" y1="${f(py)}" x2="${f(px + wd / 2 + 2)}" y2="${f(py)}" stroke="${OUT}" stroke-width="5" stroke-linecap="round"/>`; }
      for (let k = 0; k < 3; k++) { const q = 0.55 + k * 0.17, px = x + sw * q * q, py = bottom + (top - bottom) * q; const dir = (i + k) % 2 ? 1 : -1; s += `<path d="M${f(px)},${f(py)} q${f(dir * 50)},${f(-22)} ${f(dir * 86)},${f(8)} q${f(-dir * 40)},${f(-4)} ${f(-dir * 86)},${f(-8)}z" fill="#4e9d3c" stroke="${OUT}" stroke-width="3.5"/>`; }
    });
    return s;
  };

  PW.house = (x, gy, s) => `<g transform="translate(${f(x)} ${f(gy)}) scale(${s})" stroke="${OUT}" stroke-width="6" stroke-linejoin="round">` +
    `<rect x="-90" y="-130" width="180" height="130" rx="6" fill="#f6e3b9"/><path d="M-112,-126 L0,-214 L112,-126Z" fill="#c8704c"/>` +
    `<rect x="-24" y="-82" width="48" height="82" rx="24" fill="#8a5a3a"/><rect x="40" y="-100" width="34" height="34" rx="6" fill="#bfe6f4"/>` +
    `<circle cx="12" cy="-38" r="4" fill="#ffd96a" stroke="none"/><rect x="52" y="-196" width="26" height="46" fill="#a85a3c"/></g>`;

  PW.sakura = (x, gy, s, t, seed) => {
    const r = PW.rng(seed);
    let g = `<g transform="translate(${f(x)} ${f(gy)}) scale(${s})"><path d="M-14,0 Q-8,-120 -30,-250 M-10,-130 Q50,-190 96,-250 M-24,-190 Q-70,-240 -110,-270" stroke="${OUT}" stroke-width="30" fill="none" stroke-linecap="round"/><path d="M-14,0 Q-8,-120 -30,-250 M-10,-130 Q50,-190 96,-250 M-24,-190 Q-70,-240 -110,-270" stroke="#8a5a47" stroke-width="20" fill="none" stroke-linecap="round"/>`;
    for (let i = 0; i < 26; i++) { const a = r() * 6.28, d = r() * 150, cx = -10 + Math.cos(a) * d * 1.2 + (r() - 0.5) * 30, cy = -270 + Math.sin(a) * d * 0.7, c = ['#ffc2d6', '#ffb0ca', '#ff9fbd', '#ffd3e2'][i % 4]; g += `<circle cx="${f(cx)}" cy="${f(cy + Math.sin(t * 1.4 + i) * 2)}" r="${f(34 + r() * 24)}" fill="${c}" opacity=".95"/>`; }
    return g + `</g>`;
  };

  PW.petals = (L, t, n, seed) => {
    const r = PW.rng(seed); let s = '';
    for (let i = 0; i < n; i++) {
      const sp = 40 + r() * 70, x0 = r() * L.W, ph = r() * 6.28, sz = 6 + r() * 8;
      const y = PW.drift(t, sp, L.H + 80, r() * (L.H + 80)) - 40;
      const x = x0 + Math.sin(t * 1.2 + ph) * 60 + t * 30 * (r() - 0.2);
      const xx = ((x % L.W) + L.W) % L.W;
      s += `<ellipse cx="${f(xx)}" cy="${f(y)}" rx="${f(sz)}" ry="${f(sz * 0.6)}" transform="rotate(${f(t * 90 * (r() + 0.3) + ph * 40)} ${f(xx)} ${f(y)})" fill="${i % 3 ? '#ffc2d6' : '#ff9fbd'}" opacity=".92"/>`;
    }
    return s;
  };
})(window.PW);
