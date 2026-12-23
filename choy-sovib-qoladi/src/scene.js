// "Choy sovib qoladi": 30 s, 9:16. Everything is drawn on a 2D canvas. window.renderAt(t) draws second t.
import { CARDS } from './timeline.js';
const S = +(new URLSearchParams(location.search).get('w') || 1080) / 1080, cv = document.querySelector('canvas'); cv.width = 1080 * S; cv.height = 1920 * S;
let g = cv.getContext('2d'); const OL = '#140a1e', LW = 8, TAU = Math.PI * 2;
export const CUT = [0, 8.2, 15.2, 22.4, 30];
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, k) => a + (b - a) * k, sm = (k) => { k = clamp(k); return k * k * (3 - 2 * k); };
const kf = (t, ks) => { if (t <= ks[0][0]) return ks[0][1]; for (let i = 1; i < ks.length; i++) if (t < ks[i][0]) return lerp(ks[i - 1][1], ks[i][1], sm((t - ks[i - 1][0]) / (ks[i][0] - ks[i - 1][0]))); return ks[ks.length - 1][1]; };
let seed = 11; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

// ---------- ink and cel paint
const blob = (p, closed = true) => { const P = new Path2D(), n = p.length, q = (i) => (closed ? p[(i + n) % n] : p[clamp(i, 0, n - 1)]); P.moveTo(...p[0]); for (let i = 0; i < (closed ? n : n - 1); i++) { const a = q(i - 1), b = q(i), c = q(i + 1), d = q(i + 2); P.bezierCurveTo(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, c[0], c[1]); } if (closed) P.closePath(); return P; };
const poly = (p, close = true) => { const P = new Path2D(); p.forEach((a, i) => (i ? P.lineTo(...a) : P.moveTo(...a))); if (close) P.closePath(); return P; };
const ell = (x, y, a, b = a, r = 0) => { const P = new Path2D(); P.ellipse(x, y, a, b, r, 0, TAU); return P; };
const ink = (P, w = LW, c = OL) => { g.lineWidth = w; g.strokeStyle = c; g.lineJoin = g.lineCap = 'round'; g.stroke(P); };
const minus = (P, dx, dy) => { const o = new Path2D(); o.rect(-6000, -6000, 12000, 12000); o.addPath(P, new DOMMatrix().translate(dx, dy)); return o; };
let RIM = '#b6ff3c', RIMW = 5;
function cel(P, col, sh, s = 16, o = {}) {
  g.fillStyle = col; g.fill(P); g.save(); g.clip(P);
  if (sh) { g.fillStyle = sh; g.fill(minus(P, -s, -s * 0.8), 'evenodd'); }
  o.inside?.(); if (o.rim !== 0) { g.fillStyle = RIM; g.fill(minus(P, RIMW * (o.rimx ?? 1), RIMW), 'evenodd'); }
  g.restore(); if (o.lw !== 0) ink(P, o.lw || LW);
}
function tube(p, w, col, sh) { const P = blob(p, false); ink(P, w + LW * 2); ink(P, w, col); g.save(); g.translate(w * 0.2, w * 0.2); ink(P, w * 0.42, sh); g.restore(); }
const at = (x, y, r, s, f) => { g.save(); g.translate(x, y); g.rotate(r); Array.isArray(s) ? g.scale(...s) : g.scale(s, s); f(); g.restore(); };
const elbow = (a, b, L1, L2, side) => { const d = Math.min(Math.hypot(b[0] - a[0], b[1] - a[1]), L1 + L2), h = Math.sqrt(Math.max(0, ((L1 + L2) / 2) ** 2 - d * d / 4)); return [(a[0] + b[0]) / 2 + side * h * 0.78, (a[1] + b[1]) / 2 + h * 0.5]; }; // cartoon arm: elbow always out and down, never pops

// ---------- lip sync: letters to mouth shapes [width, open, round, teeth]
const VIS = { a: [1, 1, 0.2, 1], o: [0.62, 0.85, 1, 0], u: [0.42, 0.5, 1, 0], e: [1.1, 0.6, 0.1, 1], i: [1.2, 0.38, 0, 1], m: [0.9, 0, 0, 0], f: [0.9, 0.16, 0, 1], l: [0.95, 0.42, 0.2, 1], s: [1, 0.2, 0, 1] };
const vis = (c) => ({ a: 'a', o: 'o', "ó": 'u', u: 'u', e: 'e', i: 'i', m: 'm', b: 'm', p: 'm', f: 'f', v: 'f', l: 'l', n: 'l', d: 'l', t: 's', r: 'l' })[c] || 's';
const VISEMES = { u: [], s: [] };
for (const c of CARDS) for (const [w, a, b] of c.words) { const L = [...w.toLowerCase().replace(/[og]‘/g, (m) => (m[0] === 'o' ? 'ó' : 'g')).replace(/sh|ch|ng/g, 's').replace(/[^a-zó]/g, '')].map(vis), W = L.map((v) => ('aoueió'.includes(v) ? 1.8 : 1)), T = W.reduce((x, y) => x + y); let x = a; L.forEach((v, i) => { const d = (b - a) * W[i] / T; VISEMES[c.who].push([x, x + d, VIS[v]]); x += d; }); }
const REST = [0.8, 0, 0, 0]; const mouthRaw = (who, t) => VISEMES[who].find((v) => t >= v[0] && t < v[1])?.[2] || REST;
const mouthAt = (who, t) => mouthRaw(who, t).map((v, i) => v * 0.75 + mouthRaw(who, t - 0.05)[i] * 0.25);
const talking = (who, t) => CARDS.some((c) => c.who === who && t > c.words[0][1] - 0.05 && t < c.words[c.words.length - 1][2] + 0.05);
function mouth(x, y, m, size, smile) {
  const w = size * m[0], h = size * 1.15 * m[1], r = m[2]; if (h < 4) { ink(blob([[x - w * 0.8, y - smile * 9], [x, y + smile * 9], [x + w * 0.8, y - smile * 9]], false), 7); return; }
  const cx = w * lerp(0.95, 0.75, r), P = blob([[x - cx, y - smile * 5], [x - cx * 0.55, y - h * lerp(0.22, 0.5, r)], [x + cx * 0.55, y - h * lerp(0.22, 0.5, r)], [x + cx, y - smile * 5], [x + cx * 0.62, y + h * 0.62], [x, y + h * 0.8], [x - cx * 0.62, y + h * 0.62]]);
  cel(P, '#4a0f2a', null, 0, { rim: 0, lw: 7, inside() { g.fillStyle = '#e8627c'; g.fill(ell(x, y + h * 0.78, cx * 0.62, h * 0.36)); if (m[3] > 0.4) { g.fillStyle = '#fff6df'; g.fillRect(x - w, y - h, w * 2, h * lerp(0.86, 0.6, r) + 4); } } });
}
// eye: open 0..1 upper lid, low 0..1 lower lid, px/py gaze -1..1
function eye(x, y, r, e, skin, tilt = 0) {
  const P = ell(x, y, r, r * 1.04); g.fillStyle = '#fffdf2'; g.fill(P); g.save(); g.clip(P);
  g.fillStyle = OL; g.fill(ell(x + e.px * r * 0.5, y + e.py * r * 0.5, r * e.pupil)); g.fillStyle = '#fff'; g.fill(ell(x + e.px * r * 0.5 - r * 0.09, y + e.py * r * 0.5 - r * 0.1, r * e.pupil * 0.32));
  const ly = y - r * 1.1 + (1 - e.open) * r * 2.2; if (e.open < 0.98) { const L = poly([[x - r * 1.5, y - r * 2], [x + r * 1.5, y - r * 2], [x + r * 1.5, ly + tilt * r], [x - r * 1.5, ly - tilt * r]]); g.fillStyle = skin; g.fill(L); ink(poly([[x - r * 1.5, ly - tilt * r], [x + r * 1.5, ly + tilt * r]], false), 6); }
  if (e.low > 0.02) { g.fillStyle = skin; g.fill(ell(x, y + r * 2.05 - e.low * r * 0.9, r * 1.4, r)); ink(ell(x, y + r * 2.05 - e.low * r * 0.9, r * 1.4, r), 5); }
  g.restore(); ink(P, 7);
}
const blink = (t, p, o) => { const k = (t + o) % p; return k < 0.14 ? 0 : 1; };
function hand(x, y, r, col, sh, mode, flip = 1) {
  at(x, y, r, [flip, 1], () => {
    if (mode === 'open') for (const [a, l] of [[-0.62, 34], [-0.2, 42], [0.2, 40], [0.6, 32]]) tube([[0, -6], [Math.sin(a) * l, -Math.cos(a) * l]], 13, col, sh);
    cel(ell(0, 0, 25, 22), col, sh, 9, { rim: 0 }); if (mode === 'hold') for (let i = 0; i < 4; i++) tube([[14, -15 + i * 11], [-13, -17 + i * 11]], 9, col, sh); if (mode !== 'hold') tube([[12, 4], [30, -10]], 12, col, sh);
  });
}
// ---------- props
function bowl(x, y, s = 1, fill = 0.8, r = 0, tea = '#f2a11d') {
  at(x, y, r, s, () => { const P = blob([[-46, -26], [-40, 8], [-22, 27], [0, 30], [22, 27], [40, 8], [46, -26], [0, -20]]);
    cel(P, '#f7f3ff', '#b9b3e0', 11, { lw: 7, inside() { g.fillStyle = '#2647c4'; g.fillRect(-60, 18, 120, 5); for (let i = -2; i < 3; i++) { g.fillStyle = '#2647c4'; g.fill(ell(i * 19, 0, 8, 10)); g.fillStyle = '#fff'; g.fill(ell(i * 19, -1, 3.4, 5)); } } });
    const R = ell(0, -26, 46, 12); g.fillStyle = '#dcd6f5'; g.fill(R); if (fill > 0.03) { g.save(); g.clip(R); g.fillStyle = tea; g.fill(ell(0, -26 + (1 - fill) * 9, 43 * lerp(0.6, 1, fill), 10)); g.fillStyle = '#ffd766'; g.fill(ell(-14, -28 + (1 - fill) * 9, 12, 3)); g.restore(); } ink(R, 6); });
}
function teapot(x, y, s, r = 0) {
  at(x, y, r, s, () => { tube([[-52, 4], [-84, -10], [-92, -44], [-108, -52]], 20, '#e0a126', '#9a5c12'); ink(blob([[56, -34], [104, -44], [104, 26], [58, 24]], false), 30); ink(blob([[56, -34], [104, -44], [104, 26], [58, 24]], false), 14, '#c4801a');
    cel(blob([[-40, -46], [-66, 0], [-46, 44], [0, 52], [46, 44], [66, 0], [40, -46], [0, -52]]), '#e8ad2e', '#a3631a', 20, { inside() { g.fillStyle = '#fff0a0'; g.fill(ell(-32, -14, 7, 18, 0.35)); g.strokeStyle = '#a3631a'; g.lineWidth = 5; g.beginPath(); g.arc(24, 4, 13, 0.4, 3.4); g.stroke(); } });
    cel(blob([[-42, -46], [-22, -66], [0, -70], [22, -66], [42, -46], [0, -40]]), '#f0bb3e', '#a3631a', 9); cel(ell(0, -78, 11), '#f0bb3e', '#a3631a', 6); });
}
function steam(x, y, t, s = 1, a = 1) { for (let i = 0; i < 3; i++) { const k = (t * 0.33 + i / 3) % 1, h = 150 * s, p = []; for (let j = 0; j < 6; j++) { const q = j / 5; p.push([x + (i - 1) * 17 * s + Math.sin(q * 5 + t * 2.2 + i * 2) * (7 + q * 16) * s, y - (k * 70 * s) - q * h * 0.6]); } g.globalAlpha = a * Math.sin(k * Math.PI) * 0.85; ink(blob(p, false), 15 * s); ink(blob(p, false), 7 * s, '#f4ffe0'); } g.globalAlpha = 1; }
function paper(x, y, r, t) { at(x, y, r, 1, () => { const w = Math.sin(t * 22) * 7; cel(blob([[-92, -58], [0, -64 + w], [92, -56], [98, 0], [90, 60], [0, 54 + w], [-90, 60], [-96, 0]]), '#f6f0d2', '#c9c08c', 9, { rim: 0, inside() { g.fillStyle = '#5a2b91'; g.font = '800 40px B'; g.textAlign = 'center'; g.fillText('∞ + 1 = ∞', 0, -12); g.fillText('biz = 0', 0, 36); g.strokeStyle = '#d3263e'; g.lineWidth = 5; g.beginPath(); g.ellipse(2, 24, 74, 23, -0.05, 0, 6.6); g.stroke(); } }); }); }

// ---------- USTOZ
const USK = '#e9b98f', USD = '#b97c62', ROBE = '#9c2438', ROBD = '#5c1130';
function ustoz(st, t) {
  const br = Math.sin(t * 1.9) * 3, hx = st.hx || 0, hy = -392 + br + (st.hy || 0), shL = [-92, -262 + br + st.shr], shR = [92, -262 + br + st.shr];
  const body = blob([[0, -318 + br + st.shr], [70, -304 + br + st.shr], [120, -232 + br], [142, -120], [196, -40], [190, 8], [110, 24], [0, 28], [-110, 24], [-190, 8], [-196, -40], [-142, -120], [-120, -232 + br], [-70, -304 + br + st.shr]]);
  for (const s of [-1, 1]) cel(blob([[s * 60, 4], [s * 128, 2], [s * 158, 14], [s * 172, 6], [s * 160, 36], [s * 80, 40]]), '#d8901f', '#8d4f14', 9);
  cel(body, ROBE, ROBD, 34, { inside() {
    g.strokeStyle = 'rgba(40,4,26,.38)'; g.lineWidth = 4; for (let i = -9; i < 10; i++) { g.beginPath(); g.moveTo(i * 46 - 190, -340); g.lineTo(i * 46 + 190, 40); g.moveTo(i * 46 + 190, -340); g.lineTo(i * 46 - 190, 40); g.stroke(); }
    const patch = (P, c) => { g.fillStyle = c; g.fill(P); ink(P, 5); g.setLineDash([9, 9]); ink(P, 3, '#f5e6b8'); g.setLineDash([]); }; patch(poly([[70, -120], [128, -132], [138, -72], [82, -62]]), '#4d7a2c'); patch(poly([[-128, -60], [-74, -70], [-66, -16], [-122, -8]]), '#6b3fa0');
    const V = blob([[-26, -330], [-20, -160], [-30, 40], [26, 40], [20, -160], [30, -330]]); g.fillStyle = '#e3aa2d'; g.fill(V); ink(V, 5); ink(poly([[0, -330], [0, 40]], false), 5);
  } });
  const arm = (sh, h, side) => { const e = elbow(sh, h, 125, 118, side); tube([sh, e, [lerp(e[0], h[0], 0.86), lerp(e[1], h[1], 0.86)]], 56, ROBE, ROBD); };
  const drawHand = (h, mode, f, r = 0) => hand(h[0], h[1], r, USK, USD, mode, f);
  if (!st.armFront) { arm(shL, st.lh, -1); if (!st.noR) arm(shR, st.rh, 1); }
  at(hx, hy, st.rot, 1, () => {
    for (const s of [-1, 1]) { cel(ell(s * 95, 4, 20, 34, s * 0.12), USK, USD, 9); ink(blob([[s * 92, -10], [s * 101, 2], [s * 93, 16]], false), 5); }
    // beard behind the mouth, then the braid
    const sw = st.swing + Math.sin(t * 1.6) * 0.05; for (let i = 6; i >= 0; i--) { const x = Math.sin(sw) * i * 27, y = 146 + i * 27, w = 31 - i * 2.6, f = i % 2 ? 1 : -1; if (i === 6) cel(blob([[x - 11, y - 20], [x + 11, y - 20], [x + 21, y + 12], [x + 2, y + 44], [x - 19, y + 12]]), '#e3e5f4', '#9b9cc6', 9, { lw: 6 }); else { for (const q of [-f, f]) cel(ell(x + q * w * 0.42, y, w * 0.86, 17, -q * 0.72), '#eceefa', '#a9aad0', 8, { lw: 5, rim: 0 }); } if (i === 5) cel(blob([[x - 20, y + 8], [x + 20, y + 8], [x + 19, y + 24], [x - 19, y + 24]]), '#eab135', '#9a5c12', 5, { lw: 6 }); }
    cel(blob([[0, -122], [60, -108], [92, -52], [88, 14], [70, 62], [0, 92], [-70, 62], [-88, 14], [-92, -52], [-60, -108]]), USK, USD, 20, { inside() { g.fillStyle = '#c98d6c'; for (const [x, y, r] of [[-48, -88, 7], [-34, -98, 4], [56, -80, 5]]) g.fill(ell(x, y, r, r * 0.8)); g.fillStyle = 'rgba(255,255,255,.5)'; g.fill(ell(-34, -106, 24, 8, -0.4)); } });
    for (const [y, w] of [[-90, 36], [-76, 46]]) ink(blob([[-w, y + 5], [-w * 0.3, y - 2], [w * 0.3, y + 3], [w, y + 1]], false), 4, USD);
    cel(blob([[-90, 12], [-88, 70], [-52, 132], [0, 160], [52, 132], [88, 70], [90, 12], [62, 48], [0, 58], [-62, 48]]), '#e3e5f4', '#9b9cc6', 20, { inside() { for (const x of [-46, -22, 24, 46]) ink(blob([[x, 74], [x * 0.8, 110], [x * 0.4, 146]], false), 4, '#9b9cc6'); } });
    mouth(0, 88, st.m, 34, st.smile);
    const e = { open: st.lid * (st.noBlink ? 1 : blink(t, 4.1, 1.2)), low: st.low, px: st.px, py: st.py, pupil: 0.27 };
    for (const s of [-1, 1]) ink(blob([[s * 12, 22], [s * 34, 31], [s * 58, 20]], false), 5, USD); eye(-35, -12, 32, e, '#d3a07c', 0.1); eye(35, -12, 32, e, '#d3a07c', -0.1);
    ink(ell(36, -11, 43), 17); ink(ell(36, -11, 43), 8, '#eab135'); g.globalAlpha = 0.35; g.fillStyle = '#c8ff7a'; g.fill(poly([[14, -34], [30, -46], [62, 8], [48, 20]])); g.globalAlpha = 1;
    const ch = blob([[78, -4], [104, 60], [96, 128], [70, 170]], false); ink(ch, 9); ink(ch, 4, '#eab135');
    cel(blob([[-11, -14], [-20, 24], [-24, 44], [-6, 58], [16, 52], [22, 34], [12, -14]]), '#eda788', '#bd6f5c', 9, { rim: 0 });
    for (const s of [-1, 1]) cel(blob([[0, 54], [s * 30, 50], [s * 62, 66], [s * 88, 92], [s * 58, 90], [s * 26, 80], [s * 4, 74]]), '#f1f2fb', '#a9aad0', 7, { lw: 6 });
    for (const s of [-1, 1]) at(s * 36, -58 + st.brow, s * st.ba, 1, () => cel(blob([[-34, 2], [-16, -13], [14, -13], [40, -2], [30, 9], [-6, 7]]), '#f1f2fb', '#a9aad0', 7, { lw: 6 }));
  });
  if (st.armFront) { arm(shL, st.lh, -1); arm(shR, st.rh, 1); }
  if (st.bowl) { bowl(st.bowl[0], st.bowl[1], 0.92, st.bowl[2], st.bowl[3]); drawHand([st.bowl[0] - 40, st.bowl[1] + 8], 'hold', -1); drawHand([st.bowl[0] + 40, st.bowl[1] + 8], 'hold', 1); } else { drawHand(st.lh, st.lm || 'rest', -1, st.lr || 0); if (!st.noR) drawHand(st.rh, st.rm || 'rest', 1, st.rr || 0); }
}
// ---------- SHOGIRD
const SSK = '#f7c79c', SSD = '#cf875f', SUIT = '#f47a1c', SUD = '#a83f12', HAIR = '#c65a1e', HD = '#7c2c12';
const CURL = [[-76, -30, 24], [-86, -66, 28], [-70, -104, 31], [-36, -128, 33], [4, -138, 34], [42, -126, 32], [72, -100, 30], [86, -62, 27], [77, -28, 22], [-44, -92, 26], [-8, -98, 28], [30, -92, 25], [56, -72, 20], [-64, -68, 20]];
function shogird(st, t) {
  const br = Math.sin(t * 2.6 + 1) * 3, y0 = -438 + br + (st.hy || 0), shL = [-60, -276 + br + st.shr], shR = [60, -276 + br + st.shr];
  tube([[0, -300 + br], [st.hx * 0.6, y0 + 70]], 34, SSK, SSD);
  for (const s of [1, -1]) { tube([[s * 40, -26], [s * 150, -40], [s * 150, -10], [s * -10, 6]], 58, SUIT, SUD); cel(blob([[s * -8, -20], [s * -46, -18], [s * -84, 0], [s * -86, 26], [s * -8, 32]]), '#5b3c9e', '#33206a', 12); }
  cel(blob([[0, -326 + br + st.shr], [56, -312 + br + st.shr], [76, -240 + br], [74, -90], [84, -8], [0, 6], [-84, -8], [-74, -90], [-76, -240 + br], [-56, -312 + br + st.shr]]), SUIT, SUD, 26, { inside() { ink(poly([[0, -330], [0, 10]], false), 6); for (let y = -300; y < 0; y += 20) ink(poly([[-7, y], [7, y]], false), 4); const P = poly([[20, -200], [60, -200], [56, -152], [24, -152]]); g.fillStyle = '#ff9a3a'; g.fill(P); ink(P, 5); g.fillStyle = '#8dff2e'; g.fill(ell(40, -176, 9)); ink(ell(40, -176, 9), 4); } });
  cel(blob([[-52, -322 + br + st.shr], [0, -296 + br + st.shr], [52, -322 + br + st.shr], [60, -290 + br + st.shr], [0, -266 + br + st.shr], [-60, -290 + br + st.shr]]), '#ffb04a', SUD, 9);
  const arm = (sh, h, side) => { const e = elbow(sh, h, 122, 116, side); tube([sh, e, [lerp(e[0], h[0], 0.84), lerp(e[1], h[1], 0.84)]], 42, SUIT, SUD); const c = [lerp(e[0], h[0], 0.84), lerp(e[1], h[1], 0.84)]; cel(ell(c[0], c[1], 25), '#ffb04a', SUD, 8); };
  if (!st.armFront) { arm(shL, st.lh, -1); arm(shR, st.rh, 1); }
  at(st.hx, y0, st.rot, 1, () => {
    for (const s of [-1, 1]) { cel(ell(s * 82, 6, 27, 36, s * 0.35), SSK, SSD, 10); ink(blob([[s * 80, -10], [s * 94, 2], [s * 82, 20]], false), 5, SSD); }
    for (const c of CURL.slice(0, 9)) ink(ell(...c.slice(0, 2), c[2]), LW * 2);
    cel(blob([[0, -112], [54, -98], [76, -40], [70, 30], [44, 84], [0, 104], [-44, 84], [-70, 30], [-76, -40], [-54, -98]]), SSK, SSD, 17);
    g.fillStyle = '#c9713f'; for (const [x, y] of [[-52, 32], [-42, 42], [-58, 46], [-34, 32], [50, 32], [40, 42], [57, 46], [33, 32]]) g.fill(ell(x, y, 4));
    for (const c of CURL) ink(ell(c[0], c[1] + st.bounce * (c[1] < -90 ? 1 : 0.4), c[2]), LW * 2); for (const c of CURL) { const y = c[1] + st.bounce * (c[1] < -90 ? 1 : 0.4); cel(ell(c[0], y, c[2]), HAIR, HD, 11, { lw: 0, rim: c[0] < 20 && c[1] < -60 ? 1 : 0 }); g.strokeStyle = OL; g.lineWidth = 5; g.beginPath(); g.arc(c[0], y, c[2] * 0.52, 0.5, 4.2); g.stroke(); }
    const e = { open: st.lid * blink(t, 3.3, 0.4), low: st.low, px: st.px, py: st.py, pupil: st.pupil }; eye(-33, -8, 35, e, '#eab488', 0); eye(33, -8, 35, e, '#eab488', 0);
    ink(blob([[-9, 26], [2, 38], [13, 28]], false), 6); mouth(0, 66, st.m, 28, st.smile);
    for (const s of [-1, 1]) at(s * 36, -58 + st.brow, s * st.ba, 1, () => { ink(blob([[-24, 3], [0, -6], [24, 3]], false), 19); ink(blob([[-24, 3], [0, -6], [24, 3]], false), 9, HD); });
    if (st.sweat) cel(blob([[-92, -46], [-82, -22], [-92, -12], [-102, -22]]), '#8fe4ff', '#4aa3e0', 5, { lw: 5, rim: 0 });
    if (st.tear) for (const s of [-1, 1]) cel(ell(s * 40, 22, 8, 11), '#aef0ff', '#5cb8ea', 4, { lw: 4, rim: 0 });
  });
  if (st.armFront) { arm(shL, st.lh, -1); arm(shR, st.rh, 1); }
  if (st.paper) paper(st.paper[0], st.paper[1], st.paper[2], t); if (st.bowl) bowl(st.bowl[0], st.bowl[1], 0.92, st.bowl[2], st.bowl[3]);
  hand(st.lh[0], st.lh[1], st.lr || 0, SSK, SSD, st.lm || 'rest', -1); hand(st.rh[0], st.rh[1], st.rr || 0, SSK, SSD, st.rm || 'rest', 1);
}

// ---------- cosmos, painted once: domain-warped vortex cut into flat bands with ink edges
const NEB = (() => { const n = 1500, c = new OffscreenCanvas(n, n), x = c.getContext('2d'), im = x.createImageData(n, n), P = new Float32Array(65536).map(() => rnd()), G = (i, j) => P[((i & 255) << 8) | (j & 255)], vn = (a, b) => { const i = Math.floor(a), j = Math.floor(b); let u = a - i, v = b - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); return lerp(lerp(G(i, j), G(i + 1, j), u), lerp(G(i, j + 1), G(i + 1, j + 1), u), v); }, fbm = (a, b) => vn(a, b) * 0.56 + vn(a * 2.1 + 9, b * 2.1) * 0.28 + vn(a * 4.3, b * 4.3 + 5) * 0.16;
  const B = [[0, 26, 12, 62], [0.40, 44, 20, 96], [0.50, 74, 30, 140], [0.575, 24, 92, 84], [0.63, 66, 158, 44], [0.70, 142, 226, 36], [0.775, 214, 255, 92]];
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const dx = i / n - 0.5, dy = j / n - 0.44, r = Math.hypot(dx, dy), a = Math.atan2(dy, dx) + 3.6 / (r * 5 + 0.55), u = Math.cos(a) * r * 6 + 20, v = Math.sin(a) * r * 6 + 20, w = fbm(u + 3, v), f = fbm(u + w * 1.7, v + fbm(u, v + 7) * 1.7) + 0.13 * Math.exp(-r * r * 26) - 0.10 * clamp(r * 2 - 0.55);
    let k = 0; while (k < B.length - 1 && f > B[k + 1][0]) k++; const lo = B[k], aa = 0.004, m = k ? clamp((f - lo[0]) / aa) : 1, q = B[Math.max(0, k - 1)], o = (j * n + i) * 4, ed = k > 2 && f - lo[0] < 0.0085 ? 0.45 : 1; for (let z = 0; z < 3; z++) im.data[o + z] = lerp(q[z + 1], lo[z + 1], m) * ed; im.data[o + 3] = 255; }
  x.putImageData(im, 0, 0); return c; })();
const STARS = Array.from({ length: 170 }, () => [rnd() * 1500 - 210, rnd() * 2100 - 100, 1.5 + rnd() ** 3 * 6, rnd() * 6]);
const star4 = (x, y, r, c = '#fffbe0') => { const p = []; for (let i = 0; i < 8; i++) { const a = i / 8 * TAU, q = i % 2 ? r * 0.28 : r; p.push([x + Math.cos(a) * q, y + Math.sin(a) * q]); } g.fillStyle = c; g.fill(poly(p)); };
function cosmos(t, cam) {
  g.save(); g.translate(540, 960); const z = 1 + (cam.z - 1) * 0.16; g.scale(z, z); g.translate(-(cam.x - 540) * 0.12, -(cam.y - 960) * 0.12);
  g.save(); g.translate(0, -230); g.rotate(-t * 0.008); g.imageSmoothingQuality = 'high'; g.drawImage(NEB, -1500, -1320, 3000, 3000); g.restore(); g.translate(-540, -960);
  for (const [x, y, r, p] of STARS) { const k = r * (0.75 + 0.35 * Math.sin(t * 2 + p)); r > 4.4 ? star4(x, y, k * 2.6) : (g.fillStyle = '#f3eaff', g.fill(ell(x, y, k))); }
  // ringed planet and a cracked moon
  at(890, 300 + Math.sin(t * 0.4) * 6, -0.35, 1, () => { const ring = (a, b) => { const P = new Path2D(); P.ellipse(0, 0, 168, 42, 0, a, b); ink(P, 34); ink(P, 20, '#ff5fb0'); ink(P, 5, '#a81f77'); }; ring(Math.PI, TAU); cel(ell(0, 0, 92), '#7a45d6', '#40208c', 26, { inside() { g.fillStyle = '#9b68f0'; g.fillRect(-100, -44, 200, 14); g.fillRect(-100, 6, 200, 22); } }); ring(0, Math.PI); });
  at(150, 560, t * 0.03, 1, () => { cel(blob([[-52, -10], [-30, -46], [14, -52], [22, -20], [50, -8], [44, 32], [6, 52], [-38, 38]]), '#a9d64a', '#4b7a2a', 16); ink(ell(-14, 6, 12), 5); ink(ell(16, 24, 7), 5); cel(blob([[44, -52], [66, -50], [72, -28], [52, -26]]), '#a9d64a', '#4b7a2a', 7, { lw: 6 }); });
  g.restore();
}
const TILES = Array.from({ length: 18 }, () => rnd());
function rooftop(t) {
  const rock = blob([[-10, 1400], [40, 1560], [130, 1640], [210, 1790], [360, 1860], [520, 1960], [680, 1850], [850, 1800], [930, 1650], [1050, 1550], [1090, 1400], [540, 1340]]);
  cel(rock, '#5b3a86', '#2e1a55', 50, { inside() { for (const [x, y, r] of [[250, 1610, 46], [700, 1680, 62], [480, 1780, 34], [880, 1560, 30]]) { g.fillStyle = '#3c2468'; g.fill(ell(x, y, r, r * 0.6)); g.save(); g.translate(0, 9); ink(ell(x, y, r, r * 0.6), 5, '#7f59b3'); g.restore(); ink(ell(x, y, r, r * 0.6), 6); } } });
  // observatory dome with telescope
  at(556, 1090, -1.36, 1, () => { cel(poly([[40, -38], [330, -52], [330, 52], [40, 38]]), '#4f8f9e', '#244b66', 24); cel(poly([[318, -64], [364, -64], [364, 64], [318, 64]]), '#e0a126', '#8d4f14', 16); cel(ell(364, 0, 17, 60), '#c8ff7a', '#5fae2a', 14); });
  cel(blob([[262, 1330], [268, 1190], [330, 1060], [440, 985], [540, 968], [640, 985], [750, 1060], [812, 1190], [818, 1330]]), '#8a7bb8', '#4d3d80', 50, { inside() { for (const k of [-200, -105, 0, 105, 200]) ink(blob([[540 + k * 0.3, 960], [540 + k * 1.05, 1120], [540 + k * 1.35, 1340]], false), 5); g.fillStyle = '#251447'; const P = poly([[500, 960], [580, 960], [592, 1150], [488, 1150]]); g.fill(P); ink(P, 6); ink(poly([[330, 1200], [360, 1230], [345, 1260], [385, 1300]], false), 6); g.fillStyle = '#a03a5a'; const Q = poly([[660, 1130], [735, 1150], [722, 1215], [648, 1196]]); g.fill(Q); ink(Q, 5); } });
  // roof slab
  cel(poly([[18, 1296], [1062, 1296], [1090, 1356], [-10, 1356]]), '#7d6cae', '#574789', 14, { inside() { for (let i = -3; i < 15; i++) ink(poly([[540 + (i * 90 - 540) * 0.95, 1290], [540 + (i * 90 - 540) * 1.05, 1360]], false), 4, '#4a3a7c'); } });
  for (let i = 0; i < 12; i++) { const x = -10 + i * 92, d = TILES[i] > 0.82 ? 22 : 62 + TILES[i] * 10; cel(blob([[x, 1354], [x + 92, 1354], [x + 90, 1354 + d], [x + 46, 1372 + d], [x + 2, 1354 + d]]), i % 2 ? '#c2417c' : '#a83270', '#6a1c55', 12); }
}
function nova(t0, t) { // silent explosion behind them
  const k = t - t0; if (k < 0) return; const x = 540, y = 470, R = 720 * (1 - Math.exp(-k * 0.95)); const jag = (r, n, j, rot) => { const p = []; for (let i = 0; i < n; i++) { const a = i / n * TAU + rot; p.push([x + Math.cos(a) * r * (i % 2 ? 1 - j : 1 + j * 0.4 * Math.sin(i * 3.7)), y + Math.sin(a) * r * (i % 2 ? 1 - j : 1)]); } return poly(p); };
  g.save(); g.globalAlpha = clamp(1.5 - k * 0.22); for (const [r, w, c] of [[R, 64, '#ff4fb4'], [R * 0.84, 46, '#8dff2e'], [R * 0.66, 26, '#fff7b0']]) { if (r > 20) { ink(ell(x, y, r, r * 0.98), w * clamp(1.2 - k * 0.15) + 14); ink(ell(x, y, r, r * 0.98), w * clamp(1.2 - k * 0.15), c); } } g.restore();
  const c = 210 * Math.exp(-k * 0.55) * clamp(k * 7) + 34; for (const [m, col] of [[1.25, '#ff4fb4'], [1, '#c8ff4a'], [0.66, '#fffdf0']]) { const P = jag(c * m, 22, 0.42, t * 0.25); ink(P, 10); g.fillStyle = col; g.fill(P); }
  if (k < 0.3) { g.fillStyle = `rgba(250,255,225,${0.75 * (1 - k / 0.3)})`; g.fillRect(-2000, -2000, 5000, 6000); }
}

// ---------- performance
const nod = (who, t) => (talking(who, t) ? Math.sin(t * 9) * 3.2 + Math.sin(t * 5.3) * 2.6 : 0);
function actS(t) { // apprentice
  const s = { hx: 0, hy: nod('s', t), rot: 0, shr: 0, m: mouthAt('s', t), smile: 0, lid: 1, low: 0, px: 0.2, py: 0, pupil: 0.24, brow: 0, ba: 0, bounce: 0, lh: [-88, -70], rh: [88, -70] };
  if (t < CUT[1]) { const p = kf(t, [[0, 1], [2.9, 1], [3.7, 0], [9, 0]]), j = Math.sin(t * 15) * p; // panic, then deflates
    s.rot = 0.05 * Math.sin(t * 7) * p + kf(t, [[3, 0], [4, -0.07], [6, 0.05]]); s.hx = kf(t, [[0, 10], [3, 14], [4, -4]]) + j * 3; s.hy += kf(t, [[0, -10], [3, -8], [4.1, 18]]); s.shr = kf(t, [[0, -14], [3, -12], [4.1, 12]]); s.bounce = j * 5; s.brow = kf(t, [[0, -20], [3, -18], [4, -4]]); s.ba = kf(t, [[0, 0.1], [3, 0.1], [4, 0.42]]); s.pupil = kf(t, [[0, 0.17], [3, 0.17], [4, 0.27]]); s.low = 1 - p > 0.5 ? 0.25 : 0; s.px = kf(t, [[0, 0.55], [2.4, 0.6], [2.9, 0], [4.3, 0], [4.7, 0.65]]); s.py = kf(t, [[3, 0], [4, 0.45], [4.4, 0.45], [4.8, 0]]); s.smile = kf(t, [[3, -0.5], [4, -1.3]]); s.sweat = t < 3.6;
    const px = 36 + j * 20, py = kf(t, [[0, -246], [3, -240], [4.1, -92]]) + Math.sin(t * 18) * 12 * p; s.paper = [px, py, j * 0.12 + 0.05]; s.lh = [px - 92, py + 26]; s.rh = [px + 92, py + 22]; s.armFront = true; s.lm = s.rm = 'hold'; }
  else if (t < CUT[2]) { const d = kf(t, [[8.2, 0], [10.2, 1]]); s.rot = -0.08 * d + Math.sin(t * 24) * 0.008; s.hy += 10 + 14 * d; s.shr = 4 + 16 * d; s.brow = -10; s.ba = 0.5; s.pupil = 0.3; s.px = 0.6 - d * 0.5; s.py = d * 0.5; s.smile = -1.6; s.low = 0.35; s.tear = true; s.bounce = 5; s.paper = [36, -84, 0.06]; s.lh = [-56, -58]; s.rh = [128, -62]; s.lm = s.rm = 'hold'; s.armFront = true; }
  else if (t < CUT[3]) { s.rot = kf(t, [[18, 0.12], [21, 0.06]]); s.px = 0.45; s.py = kf(t, [[15, 0.6], [20.6, 0.7], [21.1, -0.15]]); s.pupil = 0.33; s.brow = -17; s.ba = 0.14; s.smile = 0.7; }
  else { const sip = kf(t, [[22.9, 0], [23.6, 1], [24.5, 1], [25.0, 0]]), give = kf(t, [[27.3, 0], [28.1, 1]]), fill = kf(t, [[23.7, 0.85], [24.5, 0.05]]); s.lid = lerp(0.86, 0.14, sip); s.low = 0.3; s.smile = 1.1; s.brow = -5 - give * 8; s.px = lerp(kf(t, [[25, -0.1], [25.6, 0.5]]), 0.75, give); s.py = 0.05; s.rot = -0.05 * sip + 0.05 * give; s.shr = 8; s.pupil = 0.27; const b = [lerp(lerp(10, 4, sip), 122, give), lerp(lerp(-176, -352, sip), -206, give)]; s.bowl = [b[0], b[1], fill, -0.22 * sip]; s.lh = [lerp(b[0] - 42, -84, give), lerp(b[1] + 10, -66, give)]; s.rh = [b[0] + 40, b[1] + 12]; s.rm = 'hold'; s.lm = give > 0.5 ? 'rest' : 'hold'; s.armFront = true; }
  return s;
}
function actU(t) { // master
  const s = { hx: 0, hy: nod('u', t) * 0.7, rot: 0, shr: 0, m: mouthAt('u', t), smile: -0.4, lid: 0.52, low: 0.22, px: 0, py: 0, brow: 4, ba: 0.05, swing: 0, lh: [-104, -70], rh: [104, -70] };
  if (t < CUT[1]) { s.px = kf(t, [[0, 0], [1.5, 0], [1.7, -0.75], [4.2, -0.75], [4.4, -0.55], [6.2, -0.55], [6.5, 0]]); s.rot = kf(t, [[4.3, 0], [4.7, -0.06], [6.2, -0.05], [6.8, 0.03]]); s.brow = kf(t, [[4.3, 5], [4.6, -9], [5.6, -8], [6, 5]]); s.lid = kf(t, [[0, 0.5], [4.3, 0.46], [4.6, 0.6], [6, 0.44]]); const h = kf(t, [[5.7, 0], [6.1, 1], [7.4, 1], [7.9, 0]]); s.lh = [lerp(-104, -150, h), lerp(-70, -168, h)]; s.lm = h > 0.3 ? 'open' : 'rest'; s.lr = -0.3 * h; s.armFront = true; }
  else if (t < CUT[2]) { const sigh = Math.sin(clamp((t - 9.9) / 1.2) * Math.PI); s.shr = -20 * sigh + kf(t, [[10.6, 0], [11.4, 14]]); s.hy += -10 * sigh + kf(t, [[10.6, 0], [11.4, 10]]); s.lid = kf(t, [[9.9, 0.5], [10.5, 0.15], [11, 0.5], [13, 0.62], [14.7, 0.4]]); s.px = kf(t, [[10.8, -0.3], [11.2, -0.55], [12.9, -0.55], [13.2, -0.1]]); s.py = kf(t, [[10.8, 0.1], [11.2, -0.75], [12.8, -0.75], [13.2, 0.1]]); s.rot = kf(t, [[10.8, 0], [11.3, 0.07], [12.8, 0.07], [13.3, -0.03]]); s.ba = 0.3; s.brow = 0; s.smile = -1; if (sigh > 0.55 && !talking('u', t)) s.m = [0.45, 0.35, 1, 0]; }
  else if (t < CUT[3]) { const w = kf(t, [[15.4, 0], [17.5, 1]]); s.lid = lerp(0.5, 0.72, w); s.low = 0.22 + 0.28 * w; s.smile = lerp(-0.4, 1.5, w); s.brow = lerp(3, -7, w); s.ba = 0.18; s.px = kf(t, [[15.4, -0.2], [20.9, -0.25], [21.3, -0.75]]); s.py = kf(t, [[15.4, 0.6], [16, 0.6], [16.3, 0.1], [17.2, 0.1], [17.6, 0.65], [19.8, 0.65], [20.2, 0]]); s.rot = kf(t, [[16, 0], [16.6, -0.05], [19, 0.03], [21, -0.05]]); }
  else { const sip = kf(t, [[27.0, 0], [27.35, 1], [27.9, 1], [28.4, 0]]); s.smile = 1.4; s.low = 0.42; s.lid = lerp(kf(t, [[22.4, 0.66], [28.2, 0.62], [28.6, 0.8]]), 0.1, sip); s.px = kf(t, [[22.4, -0.6], [24.6, -0.55], [25, 0], [28, 0], [28.5, -0.75]]); s.brow = kf(t, [[22.4, -4], [28.3, -4], [28.7, -15]]); s.rot = kf(t, [[22.4, -0.05], [24.8, 0.02], [28.4, 0], [28.8, -0.07]]); const b = [0, lerp(-140, -296, sip)]; s.bowl = [b[0], b[1], kf(t, [[27.3, 0.8], [27.9, 0.45]]), 0]; s.lh = [-42, b[1] + 10]; s.rh = [42, b[1] + 10]; s.armFront = true; }
  return s;
}
// ---------- text
function label(txt, x, y, size, col, hl, o = 26) { g.font = `800 ${size}px B`; g.textAlign = 'left'; g.lineJoin = 'round'; const ws = txt.map((w) => g.measureText(w).width), sp = size * 0.26, tot = ws.reduce((a, b) => a + b) + sp * (txt.length - 1); let c = x - tot / 2; const k = Math.min(1, 940 / tot); g.save(); g.translate(x, y); g.scale(k, k); g.translate(-x, -y); txt.forEach((w, i) => { g.lineWidth = o; g.strokeStyle = OL; g.strokeText(w, c, y); c += ws[i] + sp; }); c = x - tot / 2; txt.forEach((w, i) => { g.fillStyle = i === hl ? '#c6ff3d' : col; g.fillText(w, c, y); c += ws[i] + sp; }); g.restore(); }
function subs(t) { const i = CARDS.findIndex((c, j) => t >= c.words[0][1] - 0.08 && t < Math.min(c.words[c.words.length - 1][2] + 0.35, CARDS[j + 1] ? CARDS[j + 1].words[0][1] - 0.08 : 99)); if (i < 0) return; const c = CARDS[i], p = clamp((t - c.words[0][1] + 0.08) / 0.12), hl = c.words.findLastIndex((w) => t >= w[1] - 0.03); at(540, 1500, 0, 0.86 + 0.14 * sm(p) + 0.05 * Math.sin(p * Math.PI), () => label(c.words.map((w) => w[0]), 0, 0, 84, '#ffffff', hl)); }

const view = (cam, f) => { g.save(); g.translate(540, 960); g.scale(cam.z, cam.z); g.rotate(cam.r || 0); g.translate(-cam.x, -cam.y); f(); g.restore(); };
const tint = (c, op = 'multiply') => { g.save(); g.globalCompositeOperation = op; g.fillStyle = c; g.fillRect(0, 0, 1080, 1920); g.restore(); };
window.renderAt = (tt) => {
  const t = tt, q = Math.floor(tt * 15 + 1e-6) / 15; // drawings move on twos, camera and sky on ones
  g.setTransform(S, 0, 0, S, 0, 0); RIM = '#b6ff3c'; RIMW = 5; const sh = CUT.findIndex((c, i) => t >= c && t < CUT[i + 1]);
  if (sh === 0 || sh === 3) {
    const k = sh ? (t - CUT[3]) / 7.6 : t / 8.2, cam = sh ? { x: 540, y: lerp(1000, 965, sm(k)), z: lerp(1.2, 0.86, sm(k)) } : { x: 540, y: lerp(965, 1000, k), z: lerp(0.86, 1.17, sm(k)) };
    cosmos(t, cam); if (sh) view({ x: 540, y: 960, z: lerp(1.08, 0.95, k) }, () => nova(25.6, t));
    view(cam, () => { if (sh && t > 25.6) RIM = t < 26.2 ? '#fffbd0' : '#ff8fd0'; g.translate(0, Math.sin(t * 0.7) * 5); rooftop(t); at(266, 1318, 0, 1, () => shogird(actS(q), q)); at(812, 1318, 0, 1, () => ustoz(actU(q), q));
      teapot(545, 1286, 0.86); if (!sh) { bowl(462, 1326, 0.78, 0); bowl(636, 1326, 0.78, 0); } else steam(812, 1318 + actU(q).bowl[1] - 36, q, 0.6, 0.9); });
    if (sh) { const w = g.createRadialGradient(540, 1240, 40, 540, 1240, 560); w.addColorStop(0, 'rgba(255,170,60,.34)'); w.addColorStop(1, 'rgba(255,150,60,0)'); tint(w, 'screen'); if (t > 25.6) tint(`rgba(255,120,200,${0.2 * Math.exp(-(t - 25.6))})`, 'screen'); }
    if (!sh && t < 3.4) { const p = clamp(t / 0.16 + 0.7), o = clamp((3.4 - t) / 0.18); g.globalAlpha = o; at(540, 400, -0.045, 0.9 + 0.1 * p, () => { label(['BIZ', 'HECH'], 0, 0, 170, '#c6ff3d', -1, 40); label(['KIMMIZ'], 0, 158, 190, '#ffffff', -1, 42); }); g.globalAlpha = 1; }
  } else if (sh === 1) {
    const p = sm((t - 9.95) / 1.0), cam = { x: lerp(290, 800, p), y: lerp(1000, 975, p), z: 1.72 + 0.1 * (t - 8.2) / 7 }; cosmos(t, cam);
    { const k = t - 11.75, x = 300, y = 440; if (k < 0 || k < 1.1) { const r = k < 0 ? 62 + Math.sin(t * 9) * 5 : 62 * (1 - sm(k / 0.9)) * (1 + 0.25 * Math.sin(k * 40)); if (r > 1) { g.globalAlpha = p; star4(x, y, r + 14, OL); star4(x, y, r, '#fff7b0'); g.globalAlpha = 1; } } if (k > 0.75 && k < 2.6) { const c = (k - 0.75) / 1.85; g.globalAlpha = 1 - c; for (let i = 0; i < 4; i++) { const P = ell(x + Math.sin(i * 2 + c * 3) * 24 * c, y - i * 20 * c - c * 40, 13 + c * 15); ink(P, 10); g.fillStyle = '#8a7bb8'; g.fill(P); } g.globalAlpha = 1; } }
    view(cam, () => { rooftop(t); at(266, 1318, 0, 1, () => shogird(actS(q), q)); at(812, 1318, 0, 1, () => ustoz(actU(q), q)); teapot(545, 1286, 0.86); }); tint('rgba(150,120,225,.62)');
  } else {
    cosmos(t, { x: 640, y: 900, z: 1.9 }); tint('rgba(120,90,190,.5)'); RIM = '#ffd27a';
    at(655, 1560, 0, 1.92, () => { const s = actU(q); s.lh = [-120, -90]; s.noR = true; ustoz(s, q); });
    const inn = kf(q, [[20.45, 0], [21.1, 1]]); if (inn > 0) at(lerp(-330, 175, inn), 1700, 0.09, 1.78, () => shogird(actS(q), q));
    // tray, bowl, teapot in the foreground
    const pr = kf(q, [[15.2, 0.75], [15.45, 1], [18.3, 1], [18.75, 0]]), slide = kf(q, [[19.1, 0], [20.1, 1]]), bx = lerp(520, 385, slide), lv = kf(t, [[15.4, 0.1], [18.4, 0.95]]);
    cel(blob([[-60, 1392], [540, 1352], [1140, 1392], [1160, 1990], [-80, 1990]]), '#7c3b2a', '#451a26', 40, { inside() { for (let y = 1440; y < 1920; y += 74) ink(blob([[-60, y + 18], [300, y - 6], [700, y + 6], [1140, y + 20]], false), 5, '#5a2624'); } });
    if (pr > 0.93 && t < 18.45) { const e = Math.min(1, (t - 15.25) * 5), w = 11 + Math.sin(t * 40) * 1.6, P = blob([[584, 1062], [548, 1092], [530, 1160], [524, 1160 + 118 * clamp(e)]], false); ink(P, w * 2 + 14); ink(P, w * 2, '#f2a11d'); ink(P, 6, '#ffe48a'); }
    bowl(bx, 1346, 2.15, lv); steam(bx, 1262, q, 1.75, clamp((t - 16) / 1.5));
    const px = lerp(900, 790, pr), py = lerp(1300, 1080, pr), pot = [px + 162, py - lerp(20, 70, pr)], reach = kf(q, [[18.75, 0], [19.1, 1], [20.15, 1], [20.7, 0]]), h = [lerp(pot[0], bx + 118, reach), lerp(pot[1], 1366, reach) - Math.sin(reach * Math.PI) * 60], shd = [838, 1072], el = elbow(shd, h, 235, 230, 1);
    if (reach < 0.5) { tube([shd, el, h], 104, ROBE, ROBD); teapot(px, py, 1.72, -0.42 * pr); } else { teapot(px, py, 1.72, 0); tube([shd, el, h], 104, ROBE, ROBD); }
    at(h[0], h[1], 0, 1.75, () => hand(0, 0, 0, USK, USD, 'hold', 1));
    const w = g.createRadialGradient(bx, 1250, 60, bx, 1250, 900), a = 0.46 * clamp((t - 15.3) / 2.6) + 0.06; w.addColorStop(0, `rgba(255,176,60,${a})`); w.addColorStop(0.55, `rgba(255,120,60,${a * 0.42})`); w.addColorStop(1, 'rgba(255,120,60,0)'); tint(w, 'screen');
  }
  const v = g.createRadialGradient(540, 900, 700, 540, 960, 1250); v.addColorStop(0, 'rgba(20,6,40,0)'); v.addColorStop(1, 'rgba(20,6,40,.55)'); g.fillStyle = v; g.fillRect(0, 0, 1080, 1920); subs(t);
};
await document.fonts.load('800 80px B'); await document.fonts.ready; window.READY = true;
