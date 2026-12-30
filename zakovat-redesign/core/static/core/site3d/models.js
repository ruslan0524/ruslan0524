// Sahnadagi barcha buyumlar kodda quriladi (model fayli yo'q): fan buyumlari, yulduz va telefon.
import * as THREE from './three.module.min.js';

export const mats = {};

function royalTexture() { // tekis yuzada ham nur o'ynashi uchun yumshoq rang o'tishi
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d'), l = g.createLinearGradient(10, 0, 118, 128);
  l.addColorStop(0, '#7fa6ff'); l.addColorStop(0.32, '#2a58d6'); l.addColorStop(0.5, '#4d7df2'); l.addColorStop(0.68, '#1f45b4'); l.addColorStop(1, '#162f86');
  g.fillStyle = l; g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.repeat.set(0.48, 0.48); t.offset.set(0.5, 0.5); return t;
}

export function makeMaterials() {
  mats.emerald = new THREE.MeshPhysicalMaterial({ map: royalTexture(), metalness: 0.25, roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.12 });
  mats.leaf = new THREE.MeshPhysicalMaterial({ color: 0xff6b4a, metalness: 0.05, roughness: 0.3, clearcoat: 0.8, clearcoatRoughness: 0.2 });
  mats.gold = new THREE.MeshStandardMaterial({ color: 0xffcf5a, metalness: 0.85, roughness: 0.3, emissive: 0x6b4300, emissiveIntensity: 0.35 });
  mats.facet = new THREE.MeshStandardMaterial({ color: 0xffcd55, metalness: 0.92, roughness: 0.36, flatShading: true });
  mats.cream = new THREE.MeshStandardMaterial({ color: 0xf3ead0, roughness: 0.75 });
  mats.pearl = new THREE.MeshPhysicalMaterial({ color: 0xfbf4e0, roughness: 0.35, clearcoat: 0.6, clearcoatRoughness: 0.2 });
  mats.glass = new THREE.MeshPhysicalMaterial({ color: 0xe6f1ff, roughness: 0.05, transparent: true, opacity: 0.28, clearcoat: 1, side: THREE.DoubleSide, depthWrite: false });
  mats.dark = new THREE.MeshPhysicalMaterial({ color: 0x12152b, metalness: 0.6, roughness: 0.3, clearcoat: 1 });
  return mats;
}

// Studiya yorug'ligi: yaltiroq sirtlarda aks etadigan bir nechta katta "chiroq"
export function makeEnvironment(renderer) {
  const room = new THREE.Scene();
  room.background = new THREE.Color(0x8b8fa6);
  const lamp = (color, power, w, h, x, y, z) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); room.add(m);
  };
  lamp(0xfff3d6, 7, 7, 4, -4, 7, 5);
  lamp(0xfff0cf, 3.2, 2, 8, 8, 1, 4);
  lamp(0xf0c965, 6, 1.5, 9, -9, 0, -1);
  lamp(0xffe2a0, 1.1, 14, 10, 2, -2, 12);
  lamp(0x9ab4ff, 0.8, 9, 2, 0, -7, 3);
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
    ['Davomat', 'Ali bugun darsga keldi', '14:00 · Matematika', '#3d6df0'],
    ['Test natijasi', '92 ball, guruhda 2-o\'rin', 'Kimyo', '#ff7a50'],
    ['Uy vazifasi', '5 ta misol, ertagacha', 'Matematika', '#3d6df0'],
    ['Elektron kvitansiya', 'To\'lov qabul qilindi', '300 000 so\'m', '#ff7a50'],
  ];
  let drawn = -1;
  const draw = (count) => {
    if (count === drawn) return; drawn = count;
    g.fillStyle = '#fbf4e8'; g.fillRect(0, 0, 600, 1240);
    box(0, 0, 600, 190, 0, '#1b2352'); box(215, 24, 170, 40, 20, '#0a0e26');
    text('Zakovat', 44, 128, 44, 600, '#fff'); text('bot · namuna', 44, 166, 26, 400, '#b4bfe6');
    cards.slice(0, count).forEach(([title, line, small, color], i) => {
      const y = 226 + i * 238;
      box(32, y, 536, 210, 34, '#fff'); box(32, y + 42, 9, 126, 5, color);
      text(title, 72, y + 62, 34, 600, '#1a1f3d'); text(line, 72, y + 114, 30, 400, '#3c4263'); text(small, 72, y + 164, 26, 400, '#737896');
    });
    texture.needsUpdate = true;
  };
  draw(0);
  return { group, draw, redrawFonts() { const c = drawn; drawn = -1; draw(c); } };
}

