// Sahnadagi barcha buyumlar kodda quriladi (model fayli yo'q): logotip, kitob, fan buyumlari, telefon.
import * as THREE from './three.module.min.js';

export const mats = {};

function emeraldTexture() { // tekis yuzada ham nur o'ynashi uchun yumshoq rang o'tishi
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d'), l = g.createLinearGradient(10, 0, 118, 128);
  l.addColorStop(0, '#3fd07a'); l.addColorStop(0.32, '#12803f'); l.addColorStop(0.5, '#27a558'); l.addColorStop(0.68, '#0d6a33'); l.addColorStop(1, '#0a4f26');
  g.fillStyle = l; g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.repeat.set(0.48, 0.48); t.offset.set(0.5, 0.5); return t;
}

export function makeMaterials() {
  mats.emerald = new THREE.MeshPhysicalMaterial({ map: emeraldTexture(), metalness: 0.25, roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.12 });
  mats.leaf = new THREE.MeshPhysicalMaterial({ color: 0x2fae5b, metalness: 0.1, roughness: 0.3, clearcoat: 0.8, clearcoatRoughness: 0.2 });
  mats.gold = new THREE.MeshStandardMaterial({ color: 0xffcf5a, metalness: 1, roughness: 0.27 });
  mats.facet = new THREE.MeshStandardMaterial({ color: 0xffcd55, metalness: 0.92, roughness: 0.36, flatShading: true });
  mats.cream = new THREE.MeshStandardMaterial({ color: 0xf3ead0, roughness: 0.75 });
  mats.pearl = new THREE.MeshPhysicalMaterial({ color: 0xfbf4e0, roughness: 0.35, clearcoat: 0.6, clearcoatRoughness: 0.2 });
  mats.glass = new THREE.MeshPhysicalMaterial({ color: 0xdff5e6, roughness: 0.05, transparent: true, opacity: 0.28, clearcoat: 1, side: THREE.DoubleSide, depthWrite: false });
  mats.dark = new THREE.MeshPhysicalMaterial({ color: 0x07180d, metalness: 0.6, roughness: 0.3, clearcoat: 1 });
  return mats;
}

// Studiya yorug'ligi: yaltiroq sirtlarda aks etadigan bir nechta katta "chiroq"
export function makeEnvironment(renderer) {
  const room = new THREE.Scene();
  room.background = new THREE.Color(0x5a4c2a);
  const lamp = (color, power, w, h, x, y, z) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); room.add(m);
  };
  lamp(0xfff3d6, 7, 7, 4, -4, 7, 5);
  lamp(0xfff0cf, 3.2, 2, 8, 8, 1, 4);
  lamp(0xf0c965, 6, 1.5, 9, -9, 0, -1);
  lamp(0xffe2a0, 1.1, 14, 10, 2, -2, 12);
  lamp(0x57d98a, 0.8, 9, 2, 0, -7, 3);
  lamp(0xffffff, 4, 8, 1, 0, 5, -8);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const texture = pmrem.fromScene(room, 0.03).texture;
  pmrem.dispose();
  return texture;
}

const shapeOf = (points) => new THREE.Shape(points.map(([x, y]) => new THREE.Vector2(x, y)));

function solid(shape, depth, bevel, front, side, curveSegments = 24) {
  const g = new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 3, curveSegments });
  g.translate(0, 0, -depth / 2);
  return new THREE.Mesh(g, [front, side]);
}

export function makeStar(radius = 1, depth = 0.34) {
  // logotipdagidek qirrali yulduz: markazi bo'rtgan, 10 nuqta atrofda
  const p = [], ring = [];
  for (let i = 0; i < 10; i++) {
    const a = Math.PI / 2 + (i * Math.PI) / 5, r = i % 2 ? radius * 0.42 : radius;
    ring.push([Math.cos(a) * r, Math.sin(a) * r, 0]);
  }
  for (let i = 0; i < 10; i++) {
    const a = ring[i], b = ring[(i + 1) % 10];
    p.push(...a, ...b, 0, 0, depth, ...b, ...a, 0, 0, -depth);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  g.computeVertexNormals();
  return new THREE.Mesh(g, mats.facet);
}

export function makeZ() {
  const z = shapeOf([[-0.86, 1], [0.86, 1], [0.86, 0.58], [-0.22, -0.58], [0.86, -0.58], [0.86, -1], [-0.86, -1], [-0.86, -0.58], [0.22, 0.58], [-0.86, 0.58]]);
  return solid(z, 0.34, 0.06, mats.emerald, mats.gold);
}

export function makeTrail() { // yulduz izi
  return solid(shapeOf([[0, 0.16], [0.14, -0.02], [-1.5, -1.62]]), 0.08, 0.02, mats.gold, mats.gold);
}

// --- Kitob ---------------------------------------------------------------
const LEAF = 1.62, STEPS = 22, DEPTH = 2.15;

// Varaq kesimi: a — burilish burchagi (0 = o'ngda yotadi, PI = chapda), natija out[] ga yoziladi
function leafCurve(a, lift, out) {
  let x = 0, y = 0.02;
  out[0] = x; out[1] = y;
  const lag = Math.sin(a) * 0.9;
  for (let i = 1; i <= STEPS; i++) {
    const s = (i - 0.5) / STEPS;
    const h = a + (0.78 - 1.35 * s) * Math.cos(a) * lift - lag * (s - 0.3);
    x += (Math.cos(h) * LEAF) / STEPS; y += (Math.sin(h) * LEAF) / STEPS;
    out[i * 2] = x; out[i * 2 + 1] = y;
  }
  return out;
}

function pageTexture() {
  const c = document.createElement('canvas'); c.width = 256; c.height = 340;
  const g = c.getContext('2d');
  g.fillStyle = '#f7efd8'; g.fillRect(0, 0, 256, 340);
  g.fillStyle = 'rgba(15,54,26,.8)'; g.fillRect(34, 34, 110, 11);
  g.fillStyle = 'rgba(15,54,26,.28)';
  for (let i = 0; i < 13; i++) g.fillRect(34, 66 + i * 19, i % 4 === 3 ? 118 : 188, 4);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}

export function makeBook() {
  const book = new THREE.Group(), halves = [];
  for (const side of [1, -1]) {
    const half = new THREE.Group();
    const cover = new THREE.Mesh(new THREE.BoxGeometry(1.74, 0.07, DEPTH + 0.14), mats.emerald);
    cover.position.set(side * 0.87, -0.05, 0);
    const trim = new THREE.Mesh(new THREE.BoxGeometry(1.79, 0.035, DEPTH + 0.2), mats.gold);
    trim.position.set(side * 0.88, -0.095, 0);
    const c = leafCurve(0, 1, []), shape = new THREE.Shape();
    shape.moveTo(0, -0.02);
    for (let i = 0; i <= STEPS; i++) shape.lineTo(side * c[i * 2] * 0.985, c[i * 2 + 1] - 0.006);
    shape.lineTo(side * c[STEPS * 2] * 0.985, -0.02);
    const block = new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: DEPTH - 0.04, bevelEnabled: false }), mats.cream);
    block.position.z = -(DEPTH - 0.04) / 2;
    half.add(cover, trim, block); book.add(half); halves.push([half, side]);
  }
  const spine = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, DEPTH + 0.2, 16), mats.gold);
  spine.rotation.x = Math.PI / 2; spine.position.y = -0.07; book.add(spine);

  const paper = new THREE.MeshStandardMaterial({ map: pageTexture(), roughness: 0.8, side: THREE.DoubleSide });
  const sheets = [], tmp = [];
  for (let n = 0; n < 7; n++) {
    const g = new THREE.PlaneGeometry(1, 1, STEPS, 1);
    const m = new THREE.Mesh(g, paper); m.frustumCulled = false; book.add(m); sheets.push(m);
  }
  // turn[i]: 0..1 — varaq o'ngdan chapga; tilt — muqova qanoatlarining ko'tarilishi (logotipdagi kabi)
  const pose = (turns, tilt) => {
    for (const [half, side] of halves) half.rotation.z = side * tilt;
    sheets.forEach((m, n) => {
      const t = turns[n], a = tilt + t * (Math.PI - 2 * tilt);
      leafCurve(a, 1, tmp);
      const pos = m.geometry.attributes.position, up = 0.012 + (t < 0.5 ? (sheets.length - n) : n) * 0.0035;
      for (let i = 0; i <= STEPS; i++) {
        pos.setXYZ(i, tmp[i * 2], tmp[i * 2 + 1] + up, -DEPTH / 2 + 0.03);
        pos.setXYZ(i + STEPS + 1, tmp[i * 2], tmp[i * 2 + 1] + up, DEPTH / 2 - 0.03);
      }
      pos.needsUpdate = true; m.geometry.computeVertexNormals();
    });
  };
  pose(sheets.map((_, i) => (i < 4 ? 0 : 1)), 0.2);
  return { group: book, pose, count: sheets.length };
}

// --- Fan buyumlari (har biri taxminan 1 birlik) -----------------------------
const letterA = () => {
  const s = shapeOf([[-0.36, -0.36], [-0.09, 0.38], [0.09, 0.38], [0.36, -0.36], [0.19, -0.36], [0.13, -0.18], [-0.13, -0.18], [-0.19, -0.36]]);
  s.holes.push(new THREE.Path([[-0.08, -0.04], [0.08, -0.04], [0, 0.2]].map(([x, y]) => new THREE.Vector2(x, y))));
  return s;
};

function bubble(front) {
  const s = new THREE.Shape(), w = 0.62, h = 0.5, r = 0.24;
  s.moveTo(-w + r, h); s.lineTo(w - r, h); s.quadraticCurveTo(w, h, w, h - r); s.lineTo(w, -h + r); s.quadraticCurveTo(w, -h, w - r, -h);
  s.lineTo(-0.08, -h); s.lineTo(-0.36, -h - 0.26); s.lineTo(-0.34, -h); s.lineTo(-w + r, -h); s.quadraticCurveTo(-w, -h, -w, -h + r); s.lineTo(-w, h - r); s.quadraticCurveTo(-w, h, -w + r, h);
  return solid(s, 0.18, 0.05, front, mats.gold);
}
const ball = (r, m, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(new THREE.SphereGeometry(r, 28, 20), m); o.position.set(x, y, z); return o; };

const builders = {
  english() {
    const g = new THREE.Group(), a = solid(letterA(), 0.1, 0.02, mats.gold, mats.gold);
    a.position.z = 0.2; a.scale.setScalar(0.95); g.add(bubble(mats.emerald), a); return g;
  },
  german() {
    const g = new THREE.Group(), a = solid(letterA(), 0.1, 0.02, mats.emerald, mats.emerald);
    a.position.set(0, -0.07, 0.2); a.scale.setScalar(0.82);
    g.add(bubble(mats.pearl), a, ball(0.065, mats.emerald, -0.13, 0.36, 0.2), ball(0.065, mats.emerald, 0.13, 0.36, 0.2)); return g;
  },
  uzbek() { // Oʻ
    const g = new THREE.Group(), s = new THREE.Shape(), h = new THREE.Path();
    s.absellipse(0, 0, 0.5, 0.58, 0, Math.PI * 2); h.absellipse(0, 0, 0.27, 0.35, 0, Math.PI * 2); s.holes.push(h);
    const o = solid(s, 0.2, 0.05, mats.emerald, mats.gold, 40), c = new THREE.Shape();
    c.moveTo(0, 0); c.quadraticCurveTo(-0.13, 0.04, -0.1, 0.18); c.quadraticCurveTo(-0.06, 0.31, 0.09, 0.32); c.quadraticCurveTo(-0.02, 0.22, 0.06, 0.16); c.quadraticCurveTo(0.12, 0.05, 0, 0);
    const mark = solid(c, 0.14, 0.03, mats.gold, mats.gold); mark.position.set(0.6, 0.42, 0);
    o.position.x = -0.1; g.add(o, mark); return g;
  },
  math() { // π
    const s = new THREE.Shape();
    s.moveTo(-0.6, 0.22); s.quadraticCurveTo(-0.5, 0.48, -0.2, 0.48); s.lineTo(0.6, 0.48); s.lineTo(0.6, 0.27); s.lineTo(0.34, 0.27);
    s.quadraticCurveTo(0.28, -0.2, 0.36, -0.3); s.quadraticCurveTo(0.44, -0.36, 0.52, -0.24); s.lineTo(0.62, -0.32); s.quadraticCurveTo(0.42, -0.62, 0.2, -0.48);
    s.quadraticCurveTo(0.08, -0.38, 0.13, 0.27); s.lineTo(-0.12, 0.27); s.quadraticCurveTo(-0.16, -0.3, -0.34, -0.54); s.lineTo(-0.52, -0.46);
    s.quadraticCurveTo(-0.32, -0.12, -0.32, 0.27); s.quadraticCurveTo(-0.46, 0.27, -0.52, 0.18); s.closePath();
    const g = new THREE.Group(); g.add(solid(s, 0.2, 0.045, mats.emerald, mats.gold)); return g;
  },
  chemistry() {
    const g = new THREE.Group(), v = (pts) => pts.map(([x, y]) => new THREE.Vector2(x, y));
    const wall = new THREE.Mesh(new THREE.LatheGeometry(v([[0, -0.6], [0.5, -0.6], [0.56, -0.52], [0.16, 0.18], [0.16, 0.56], [0.21, 0.6]]), 40), mats.glass);
    const liquid = new THREE.Mesh(new THREE.LatheGeometry(v([[0, -0.565], [0.48, -0.565], [0.51, -0.51], [0.31, -0.16], [0, -0.16]]), 40), mats.leaf);
    const rim = new THREE.Mesh(new THREE.TorusGeometry(0.2, 0.03, 12, 40), mats.gold); rim.rotation.x = Math.PI / 2; rim.position.y = 0.6;
    const b = [ball(0.07, mats.gold, 0.07, 0, 0), ball(0.05, mats.gold, -0.05, 0, 0.03), ball(0.04, mats.gold, 0, 0, -0.04)];
    wall.renderOrder = 2; g.add(liquid, rim, ...b, wall);
    g.userData.tick = (t) => b.forEach((o, i) => { o.position.y = -0.12 + ((t * 0.28 + i * 0.33) % 1) * 0.95; });
    g.userData.tick(0); return g;
  },
  physics() {
    const g = new THREE.Group(), e = [];
    for (let i = 0; i < 4; i++) { const a = i * 1.9; g.add(ball(0.13, i % 2 ? mats.leaf : mats.emerald, Math.cos(a) * 0.1, Math.sin(a) * 0.1, (i - 1.5) * 0.07)); }
    for (let i = 0; i < 3; i++) {
      const o = new THREE.Group(); o.rotation.set(1.2, 0, 0); const holder = new THREE.Group(); holder.rotation.z = (i * Math.PI) / 3; holder.add(o);
      o.add(new THREE.Mesh(new THREE.TorusGeometry(0.62, 0.022, 10, 80), mats.gold));
      const p = ball(0.075, mats.pearl); o.add(p); e.push(p); g.add(holder);
    }
    g.userData.tick = (t) => e.forEach((p, i) => { const a = t * 1.7 + i * 2.1; p.position.set(Math.cos(a) * 0.62, Math.sin(a) * 0.62, 0); });
    g.userData.tick(0); return g;
  },
  biology() { // DNK
    const g = new THREE.Group(), n = 15, m = new THREE.Object3D();
    const A = new THREE.InstancedMesh(new THREE.SphereGeometry(0.085, 18, 14), mats.leaf, n), B = new THREE.InstancedMesh(new THREE.SphereGeometry(0.085, 18, 14), mats.gold, n);
    const R = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.022, 0.022, 0.6, 8), mats.pearl, n);
    for (let i = 0; i < n; i++) {
      const a = i * 0.5, y = (i / (n - 1) - 0.5) * 1.35;
      m.rotation.set(0, 0, 0); m.position.set(Math.cos(a) * 0.32, y, Math.sin(a) * 0.32); m.updateMatrix(); A.setMatrixAt(i, m.matrix);
      m.position.set(-Math.cos(a) * 0.32, y, -Math.sin(a) * 0.32); m.updateMatrix(); B.setMatrixAt(i, m.matrix);
      m.position.set(0, y, 0); m.rotation.set(0, -a, Math.PI / 2); m.updateMatrix(); R.setMatrixAt(i, m.matrix);
    }
    const spin = new THREE.Group(); spin.add(A, B, R); const lean = new THREE.Group(); lean.rotation.z = -0.35; lean.add(spin); g.add(lean);
    g.userData.tick = (t) => { spin.rotation.y = t * 0.8; };
    return g;
  },
  star() { const g = new THREE.Group(); g.add(makeStar(0.62, 0.22)); return g; },
};
export const makeSubject = (name) => (builders[name] ?? builders.star)();

// --- Telefon ----------------------------------------------------------------
function rounded(w, h, r) {
  const s = new THREE.Shape(), x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r); s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r); s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  return s;
}

export function makePhone() {
  const W = 1.5, H = 3.05, group = new THREE.Group();
  group.add(solid(rounded(W, H, 0.24), 0.12, 0.035, mats.dark, mats.gold));
  const canvas = document.createElement('canvas'); canvas.width = 600; canvas.height = 1240;
  const g = canvas.getContext('2d');
  const texture = new THREE.CanvasTexture(canvas); texture.colorSpace = THREE.SRGBColorSpace; texture.anisotropy = 8;
  const face = new THREE.ShapeGeometry(rounded(W - 0.06, H - 0.06, 0.2), 16), p = face.attributes.position, uv = face.attributes.uv;
  for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / (W - 0.06) + 0.5, p.getY(i) / (H - 0.06) + 0.5);
  const screen = new THREE.Mesh(face, new THREE.MeshBasicMaterial({ map: texture, toneMapped: false }));
  screen.position.z = 0.1; group.add(screen);

  const box = (x, y, w, h, r, fill) => { g.beginPath(); g.roundRect(x, y, w, h, r); g.fillStyle = fill; g.fill(); };
  const text = (s, x, y, size, weight, fill) => { g.font = `${weight} ${size}px Geist, system-ui, sans-serif`; g.fillStyle = fill; g.fillText(s, x, y); };
  const cards = [
    ['Davomat', 'Ali bugun darsga keldi', '14:00 · Matematika', '#2fae5b'],
    ['Test natijasi', '92 ball, guruhda 2-o\'rin', 'Kimyo', '#e3b33d'],
    ['Uy vazifasi', '5 ta misol, ertagacha', 'Matematika', '#2fae5b'],
    ['Elektron kvitansiya', 'To\'lov qabul qilindi', '300 000 so\'m', '#e3b33d'],
  ];
  let drawn = -1;
  const draw = (count) => {
    if (count === drawn) return; drawn = count;
    g.fillStyle = '#f4f3ee'; g.fillRect(0, 0, 600, 1240);
    box(0, 0, 600, 190, 0, '#0f361a'); box(215, 24, 170, 40, 20, '#04120a');
    text('Zakovat', 44, 128, 44, 600, '#fff'); text('bot · namuna', 44, 166, 26, 400, '#a9c4b2');
    cards.slice(0, count).forEach(([title, line, small, color], i) => {
      const y = 226 + i * 238;
      box(32, y, 536, 210, 34, '#fff'); box(32, y + 42, 9, 126, 5, color);
      text(title, 72, y + 62, 34, 600, '#10210f'); text(line, 72, y + 114, 30, 400, '#33463a'); text(small, 72, y + 164, 26, 400, '#6b7a70');
    });
    texture.needsUpdate = true;
  };
  draw(0);
  return { group, draw, redrawFonts() { const c = drawn; drawn = -1; draw(c); } };
}

export function makeDust(count) {
  const p = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) { p[i * 3] = (Math.random() - 0.5) * 13; p[i * 3 + 1] = (Math.random() - 0.5) * 8; p[i * 3 + 2] = (Math.random() - 0.5) * 5 - 1; }
  const c = document.createElement('canvas'); c.width = c.height = 32;
  const g = c.getContext('2d'), r = g.createRadialGradient(16, 16, 0, 16, 16, 16);
  r.addColorStop(0, 'rgba(255,226,150,1)'); r.addColorStop(1, 'rgba(255,226,150,0)'); g.fillStyle = r; g.fillRect(0, 0, 32, 32);
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(p, 3));
  return new THREE.Points(geo, new THREE.PointsMaterial({ map: new THREE.CanvasTexture(c), size: 0.07, transparent: true, opacity: 0.75, depthWrite: false, blending: THREE.AdditiveBlending }));
}
