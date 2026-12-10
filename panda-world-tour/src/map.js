/* Kichik dunyo xaritasi: yo'l chizig'i sahna bo'ylab uzayib boradi */
(function (PW) {
  const f = PW.f;
  const POLY = {
    eurasia: [[-10, 36], [-9, 43], [-1, 46], [-5, 48], [2, 51], [8, 54], [10, 58], [5, 62], [15, 69], [30, 71], [60, 69], [80, 73], [110, 77], [140, 72], [170, 69], [180, 66], [170, 60], [155, 58], [140, 52], [142, 46], [132, 43], [127, 38], [122, 40], [122, 31], [120, 23], [108, 21], [106, 10], [100, 13], [103, 2], [98, 8], [98, 16], [92, 22], [87, 21], [80, 15], [77, 8], [72, 20], [67, 25], [57, 25], [56, 27], [50, 30], [48, 29], [52, 24], [56, 26], [60, 22], [52, 16], [43, 13], [35, 28], [34, 31], [36, 36], [28, 37], [26, 40], [23, 37], [20, 40], [19, 42], [13, 45], [16, 41], [8, 44], [3, 43], [-5, 36]],
    africa: [[-17, 21], [-10, 30], [-6, 36], [10, 37], [20, 32], [32, 31], [35, 28], [43, 12], [51, 11], [40, -3], [40, -15], [35, -25], [27, -34], [18, -34], [12, -18], [13, -6], [9, 4], [-8, 4], [-16, 12]],
    namerica: [[-168, 66], [-140, 70], [-95, 72], [-80, 70], [-62, 60], [-55, 50], [-67, 44], [-76, 35], [-81, 25], [-97, 26], [-97, 18], [-87, 21], [-83, 10], [-78, 8], [-92, 15], [-105, 20], [-110, 24], [-114, 32], [-124, 40], [-125, 49], [-135, 58], [-150, 61], [-165, 60]],
    samerica: [[-78, 8], [-60, 10], [-50, 0], [-35, -6], [-39, -18], [-48, -27], [-58, -38], [-65, -45], [-70, -55], [-75, -48], [-72, -30], [-70, -18], [-81, -5]],
    australia: [[114, -22], [122, -17], [131, -12], [137, -12], [142, -11], [146, -19], [153, -26], [150, -37], [141, -38], [131, -31], [115, -34]],
  };
  // uy (Sichuan), Parij, Giza, Tokio, Samarqand
  const PTS = [[104, 30], [2.3, 48.9], [31.1, 29.9], [139.7, 35.7], [66.9, 39.6]];
  const mp = ([lon, lat]) => [lon + 180, 82 - lat];                  // 360 x 150 xarita maydoni
  const MW = 360, MH = 150;

  function arc(a, b, k) {          // ikki nuqta orasidagi ko'tarilgan yoy
    const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2 - Math.min(40, Math.hypot(a[0] - b[0], a[1] - b[1]) * 0.28);
    return (q) => { const u = 1 - q; return [u * u * a[0] + 2 * u * q * mx + q * q * b[0], u * u * a[1] + 2 * u * q * my + q * q * b[1]]; };
  }

  PW.routeProgress = function (t) {      // 0..4 (oyoqlar soni)
    const legs = [[4.6, 7.6], [16.3, 17.6], [25.3, 26.6], [34.3, 35.6]];
    let p = 0;
    legs.forEach(([a, b], i) => { p += PW.ease(PW.seg(t, a, b)); });
    return p;
  };

  PW.miniMap = function (L, t, appear) {
    const pop = PW.easeBack(PW.seg(t, appear, appear + 0.7));
    if (pop <= 0.01) return '';
    const w = L.map.w, sc = w / MW, h = MH * sc;
    const prog = PW.routeProgress(t);
    let g = `<g transform="translate(${f(L.map.x)} ${f(L.map.y)}) scale(${f(pop)})" style="transform-box:fill-box">`;
    g += `<rect x="-10" y="-10" width="${f(w + 20)}" height="${f(h + 20)}" rx="26" fill="#fff8e6" stroke="${PW.OUT}" stroke-width="6"/>`;
    g += `<clipPath id="mm"><rect x="0" y="0" width="${f(w)}" height="${f(h)}" rx="16"/></clipPath><g clip-path="url(#mm)"><rect width="${f(w)}" height="${f(h)}" fill="#bfe6f4"/>`;
    g += `<g transform="scale(${f(sc)})">`;
    for (const k in POLY) g += `<path d="${POLY[k].map((p, i) => (i ? 'L' : 'M') + mp(p).map(f).join(',')).join(' ')}Z" fill="#9bd27f" stroke="#5a9e4a" stroke-width="1.4" stroke-linejoin="round"/>`;
    const P = PTS.map(mp);
    // chiziq
    let d = '', head = P[0];
    for (let i = 0; i < 4; i++) {
      const q = PW.clamp(prog - i);
      if (q <= 0) break;
      const fn = arc(P[i], P[i + 1]);
      const n = Math.max(2, Math.round(24 * q));
      for (let j = 0; j <= n; j++) { const pt = fn(q * j / n); d += (d === '' ? 'M' : 'L') + f(pt[0]) + ',' + f(pt[1]) + ' '; head = pt; }
      d += (q < 1 ? '' : '');
    }
    if (d) g += `<path d="${d}" fill="none" stroke="#e5261f" stroke-width="2.6" stroke-dasharray="6 4.5" stroke-linecap="round"/>`;
    P.forEach((p, i) => { const on = prog >= i - 0.001; g += `<circle cx="${f(p[0])}" cy="${f(p[1])}" r="${on ? 4.6 : 3.2}" fill="${on ? '#e5261f' : '#fff'}" stroke="${PW.OUT}" stroke-width="1.6"/>`; });
    // uchoq belgisi
    const ang = Math.atan2(head[1] - P[0][1] * 0, 1);
    if (prog > 0 && prog < 4) g += `<g transform="translate(${f(head[0])} ${f(head[1] - 6)})"><circle r="7" fill="#fff" stroke="${PW.OUT}" stroke-width="1.6"/><path d="M-3,2 L0,-5 L3,2 L0,0.6Z" fill="#e5261f"/></g>`;
    g += `</g></g></g>`;
    return g;
  };
})(window.PW);
