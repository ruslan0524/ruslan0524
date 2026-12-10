/* Umumiy yordamchilar: vaqt egri chiziqlari, tasodifiy (urug'li) sonlar, SVG qisqartmalari */
window.PW = window.PW || {};
(function (PW) {
  PW.clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  PW.lerp = (a, b, t) => a + (b - a) * t;
  PW.seg = (t, a, b) => PW.clamp((t - a) / (b - a));           // t a..b oralig'ida 0..1
  PW.ease = (t) => t * t * (3 - 2 * t);
  PW.easeOut = (t) => 1 - Math.pow(1 - t, 3);
  PW.easeBack = (t) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); };
  PW.bounce = (t) => { // yerga tushib sakraydi
    const n1 = 7.5625, d1 = 2.75;
    if (t < 1 / d1) return n1 * t * t;
    if (t < 2 / d1) return n1 * (t -= 1.5 / d1) * t + 0.75;
    if (t < 2.5 / d1) return n1 * (t -= 2.25 / d1) * t + 0.9375;
    return n1 * (t -= 2.625 / d1) * t + 0.984375;
  };
  PW.rng = (seed) => { // mulberry32
    let a = seed >>> 0;
    return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  };
  PW.f = (n) => (Math.round(n * 100) / 100);
  PW.OUT = '#2a2230';                                           // yagona kontur rangi
  PW.grad = (id, stops, x2 = 0, y2 = 1) =>
    `<linearGradient id="${id}" x1="0" y1="0" x2="${x2}" y2="${y2}">${stops.map(([o, c]) => `<stop offset="${o}" stop-color="${c}"/>`).join('')}</linearGradient>`;
  PW.cloud = (x, y, s, fill = '#fff', op = 1) =>
    `<g transform="translate(${PW.f(x)} ${PW.f(y)}) scale(${s})" fill="${fill}" opacity="${op}"><ellipse cx="0" cy="0" rx="90" ry="34"/><circle cx="-40" cy="-22" r="38"/><circle cx="14" cy="-38" r="48"/><circle cx="58" cy="-14" r="34"/></g>`;
})(window.PW);
