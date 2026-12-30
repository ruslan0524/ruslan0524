// Osmondagi orol va ustida o'quv markazi: har fanga bitta xona. Hammasi kodda quriladi.
// Qutilar, sharlar va silindrlar InstancedMesh: butun bino bir necha chizish buyrug'ida chiqadi.
import * as THREE from './three.module.min.js';
import { makeStar, makeSubject } from './models.js';

export const CELL = 2.4, WALL = 1.15, HALF = CELL * 1.5;
const T = 0.09;
// sayr tartibi (ustun, qator): old chapdan boshlab ilon izi; old o'rta — kirish
const ORDER = [[0, 2], [0, 1], [0, 0], [1, 0], [1, 1], [2, 1], [2, 2], [2, 0]];
export const roomCenter = (i) => { const [c, r] = ORDER[i % ORDER.length]; return new THREE.Vector3((c - 1) * CELL, 0, (r - 1) * CELL); };

export const LOOK = {
  math: ['#4d7df2', 'a² + b² = c²'], physics: ['#7b61e8', 'E = mc²'], chemistry: ['#22a7c9', '2H₂ + O₂ = 2H₂O'], biology: ['#f0648a', 'DNK · RNK · oqsil'],
  english: ['#ff7a50', 'Hello, Zakovat!'], german: ['#efb02e', 'Guten Tag!'], uzbek: ['#d9558f', 'Ona tilim — g\'ururim'], star: ['#5b8def', 'Zakovat'],
};

const wave = (x, y, z) => Math.sin(x * 1.7 + z * 1.1) * 0.5 + Math.sin(z * 2.9 - x * 0.7 + y) * 0.3 + Math.sin(x * 4.3 + y * 3.1 + z * 3.7) * 0.2;

function rock(radius, depth, topColor, seed = 0) {
  const g = new THREE.IcosahedronGeometry(1, 9), p = g.attributes.position, col = new Float32Array(p.count * 3), c = new THREE.Color();
  for (let i = 0; i < p.count; i++) {
    let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const n = wave(x * 2 + seed, y * 2, z * 2 + seed), a = Math.atan2(z, x), edge = 1 + 0.05 * Math.sin(a * 5 + seed) + 0.035 * Math.sin(a * 11 + seed * 2);
    const flat = Math.hypot(x, z) || 1;
    if (y >= 0) { const r = Math.min(1, Math.acos(Math.min(1, y)) / (Math.PI / 2)); p.setXYZ(i, (x / flat) * r * radius * edge, n * 0.03 * r, (z / flat) * r * radius * edge); }
    else { const t = -y, r = Math.pow(1 - t, 0.62) * (1 + n * 0.2 * Math.min(1, t * 5)); p.setXYZ(i, (x / flat) * r * radius * edge, -Math.pow(t, 1.25) * depth * (1 + n * 0.16), (z / flat) * r * radius * edge); }
  }
  g.computeVertexNormals(); // indeksiz geometriya: har uchburchak alohida qirra
  for (let i = 0; i < p.count; i += 3) {
    const y = (p.getY(i) + p.getY(i + 1) + p.getY(i + 2)) / 3, x = p.getX(i), z = p.getZ(i), v = wave(x * 1.3, y * 2.2, z * 1.3);
    if (y > -0.16) c.set(topColor).offsetHSL(0, 0, v * 0.035);
    else c.set(y > -0.55 ? '#b9815c' : '#a08f8c').offsetHSL(0, 0, v * 0.07 + y * 0.018);
    for (let k = 0; k < 3; k++) col.set([c.r, c.g, c.b], (i + k) * 3);
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95 }));
  m.castShadow = m.receiveShadow = true; return m;
}

class Batch { // bir xil shakldagi ko'p buyum
  constructor(geometry, material) { this.g = geometry; this.m = material; this.list = []; }
  add(x, y, z, sx, sy, sz, color, ry = 0) { this.list.push([x, y, z, sx, sy, sz, color, ry]); return this; }
  build(shadow = true) {
    const mesh = new THREE.InstancedMesh(this.g, this.m, this.list.length), o = new THREE.Object3D(), c = new THREE.Color();
    this.list.forEach(([x, y, z, sx, sy, sz, color, ry], i) => { o.position.set(x, y, z); o.scale.set(sx, sy, sz); o.rotation.set(0, ry, 0); o.updateMatrix(); mesh.setMatrixAt(i, o.matrix); mesh.setColorAt(i, c.set(color)); });
    mesh.castShadow = shadow; mesh.receiveShadow = true; mesh.frustumCulled = false; return mesh;
  }
}

function board(text, title) {
  const c = document.createElement('canvas'); c.width = 768; c.height = 320;
  const g = c.getContext('2d'); g.fillStyle = '#20294f'; g.fillRect(0, 0, 768, 320);
  g.fillStyle = 'rgba(255,255,255,.05)'; for (let i = 0; i < 9; i++) g.fillRect(40 + i * 83, 20 + (i * 37) % 90, 90, 150);
  g.textAlign = 'center'; g.fillStyle = '#fff'; g.font = '500 34px "Bricolage Grotesque", system-ui, sans-serif'; g.fillText(title, 384, 62);
  g.fillStyle = '#ffe1a1'; g.font = '600 62px "Bricolage Grotesque", system-ui, sans-serif'; g.fillText(text, 384, 146);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return new THREE.Mesh(new THREE.PlaneGeometry(1.9, 0.79), new THREE.MeshStandardMaterial({ map: t, roughness: 0.7, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: 0.12 }));
}

function sign() {
  const c = document.createElement('canvas'); c.width = 1024; c.height = 200;
  const g = c.getContext('2d'); g.fillStyle = '#1b2352'; g.beginPath(); g.roundRect(0, 0, 1024, 200, 40); g.fill();
  g.fillStyle = '#ffd98a'; g.font = '700 132px "Bricolage Grotesque", system-ui, sans-serif'; g.textAlign = 'center'; g.fillText('ZAKOVAT', 512, 147);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return new THREE.Mesh(new THREE.PlaneGeometry(2.1, 0.41), new THREE.MeshStandardMaterial({ map: t, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: 0.25, roughness: 0.6, transparent: true }));
}

export function makeWorld(subjects) {
  const island = new THREE.Group(), n = Math.min(subjects.length, ORDER.length);
  const solid = new THREE.MeshStandardMaterial({ roughness: 0.82 });
  const glow = new THREE.MeshStandardMaterial({ roughness: 0.25, emissive: 0xffb65c, emissiveIntensity: 0 });
  const box = new Batch(new THREE.BoxGeometry(1, 1, 1), solid), pane = new Batch(new THREE.BoxGeometry(1, 1, 1), glow);
  const ball = new Batch(new THREE.SphereGeometry(1, 18, 14), solid), lamp = new Batch(new THREE.SphereGeometry(1, 16, 12), glow);
  const tube = new Batch(new THREE.CylinderGeometry(1, 1, 1, 18), solid), body = new Batch(new THREE.CylinderGeometry(0.62, 1, 1, 14), solid);
  const leaf = new Batch(new THREE.IcosahedronGeometry(1, 1), new THREE.MeshStandardMaterial({ roughness: 0.9, flatShading: true }));

  const ground = rock(5.75, 6.4, '#f0c987'); island.add(ground);
  const F = 0.12, H = WALL, top = F + H; // pol sathi
  box.add(0, F / 2, 0, HALF * 2 + 0.5, F, HALF * 2 + 0.5, '#f5e6cf');
  box.add(0, 0.03, HALF + 1.05, 1.5, 0.06, 1.9, '#f8ead6');

  const cream = '#fff3df', trim = '#e9cfa9';
  const hWall = (x, z, w) => box.add(x, F + H / 2, z, w, H, T, cream);
  const vWall = (x, z, d) => box.add(x, F + H / 2, z, T, H, d, cream);
  for (let c = 0; c < 3; c++) {
    const x = (c - 1) * CELL;
    hWall(x, -HALF, CELL + T); hWall(x, -HALF + CELL, CELL); hWall(x, -HALF + 2 * CELL, CELL);
    // old devor: o'rtada eshik, yonlarida katta deraza
    if (c === 1) { for (const s of [-1, 1]) box.add(x + s * 0.85, F + H / 2, HALF, 0.7, H, T, cream); box.add(x, F + H - 0.1, HALF, 1.05, 0.2, T, cream); }
    else { for (const s of [-1, 1]) box.add(x + s * 1.06, F + H / 2, HALF, 0.3, H, T, cream); box.add(x, F + 0.15, HALF, 1.84, 0.3, T, cream); box.add(x, F + H - 0.09, HALF, 1.84, 0.18, T, cream);
      pane.add(x, F + 0.63, HALF, 1.82, 0.66, 0.03, '#cfe4ff'); box.add(x, F + 0.63, HALF, 0.05, 0.66, 0.07, trim); }
    const z = x;
    for (const s of [-1, 1]) { // yon devorlar derazasi
      for (const k of [-1, 1]) box.add(s * HALF, F + H / 2, z + k * 0.97, T, H, 0.48, cream);
      box.add(s * HALF, F + 0.17, z, T, 0.34, 1.46, cream); box.add(s * HALF, F + H - 0.09, z, T, 0.18, 1.46, cream);
      pane.add(s * HALF, F + 0.65, z, 0.03, 0.62, 1.46, '#cfe4ff'); box.add(s * HALF, F + 0.65, z, 0.07, 0.62, 0.05, trim);
    }
    for (const lx of [-CELL / 2, CELL / 2]) { // ichki eshiklar
      vWall(lx, z - 0.72, 0.96); vWall(lx, z + 0.96, 0.48); box.add(lx, F + H - 0.1, z + 0.24, T, 0.2, 0.96, cream);
    }
  }
  for (const s of [-1, 1]) { box.add(0, top + 0.02, s * HALF, HALF * 2 + 0.16, 0.05, 0.16, trim); box.add(s * HALF, top + 0.02, 0, 0.16, 0.05, HALF * 2 + 0.16, trim); }

  const shirts = ['#4d7df2', '#ff7a50', '#efb02e', '#f0648a', '#7b61e8', '#22a7c9'], hair = ['#2b1d16', '#3a2418', '#151015'];
  const person = (x, y, z, k, h = 1) => { body.add(x, y + 0.13 * h, z, 0.085 * h, 0.26 * h, 0.085 * h, shirts[k % 6]); ball.add(x, y + 0.34 * h, z, 0.075 * h, 0.08 * h, 0.075 * h, '#f0c3a0'); ball.add(x, y + 0.365 * h, z + 0.012, 0.08 * h, 0.072 * h, 0.078 * h, hair[k % 3]); };

  const objects = [];
  for (let i = 0; i < ORDER.length; i++) {
    const v = roomCenter(i), { x, z } = v;
    if (i >= n) { // bo'sh joy: hovli
      box.add(x, F + 0.03, z, CELL - 0.1, 0.06, CELL - 0.1, '#f3d79b'); tube.add(x, F + 0.35, z, 0.07, 0.7, 0.07, '#8a5a3c');
      for (const [a, b, c, r] of [[0, 0.95, 0, 0.48], [0.3, 0.8, 0.15, 0.32], [-0.28, 0.85, -0.12, 0.34]]) leaf.add(x + a, F + b, z + c, r, r * 0.9, r, '#ffa08a');
      continue;
    }
    const [color, text] = LOOK[subjects[i].model] ?? LOOK.star, tint = new THREE.Color(color).lerp(new THREE.Color('#fff6ea'), 0.42).getStyle();
    box.add(x, F + 0.012, z, CELL - 0.1, 0.024, CELL - 0.1, '#e8bd8b');
    box.add(x, F + 0.028, z - 0.1, 1.5, 0.012, 1.25, tint);
    box.add(x, F + H / 2, z - CELL / 2 + 0.055, CELL - 0.1, H, 0.02, color);
    for (const s of [-1, 1]) box.add(x + s * (CELL / 2 - 0.055), F + H / 2, z - 0.72, 0.02, H, 0.94, tint);
    const b = board(text, subjects[i].name); b.position.set(x, F + 0.69, z - CELL / 2 + 0.085); island.add(b);
    box.add(x, F + 0.69, z - CELL / 2 + 0.07, 1.98, 0.87, 0.02, '#c98f5c');
    for (const s of [-1, 1]) { // parta va o'quvchilar
      box.add(x + s * 0.72, F + 0.3, z + 0.22, 0.56, 0.035, 0.32, '#d99a62'); for (const k of [-1, 1]) box.add(x + s * 0.72 + k * 0.24, F + 0.15, z + 0.22, 0.03, 0.3, 0.26, '#8f6240');
      box.add(x + s * 0.72, F + 0.325, z + 0.2, 0.17, 0.015, 0.13, '#fff'); tube.add(x + s * 0.72, F + 0.1, z + 0.54, 0.1, 0.2, 0.1, color);
      person(x + s * 0.72, F + 0.2, z + 0.54, i * 2 + (s + 1) / 2);
    }
    person(x - 0.62, F + 0.04, z - 0.72, i + 3, 1.5); // ustoz
    box.add(x + 0.93, F + 0.3, z - 0.95, 0.42, 0.6, 0.2, '#c98f5c'); // javon
    for (let k = 0; k < 6; k++) box.add(x + 0.78 + k * 0.06, F + 0.68, z - 0.95, 0.045, 0.16 + (k % 3) * 0.02, 0.13, shirts[(k + i) % 6]);
    tube.add(x, F + 0.08, z - 0.36, 0.24, 0.16, 0.24, '#fff'); tube.add(x, F + 0.165, z - 0.36, 0.26, 0.02, 0.26, '#ffcf70');
    for (const s of [-1, 1]) lamp.add(x + s * 1.06, F + H + 0.1, z - 1.12, 0.085, 0.085, 0.085, '#fff2d6');
    const o = makeSubject(subjects[i].model); o.position.set(x, F + 0.48, z - 0.36); o.scale.setScalar(0.4); o.traverse((m) => { m.castShadow = m.isMesh && !m.material.transparent; }); island.add(o); objects.push(o);
  }
  // kirish
  box.add(0, F + 0.22, CELL - 0.35, 1.1, 0.44, 0.24, '#d99a62'); box.add(0, F + 0.45, CELL - 0.35, 1.2, 0.04, 0.32, '#fff'); person(0, F + 0.2, CELL - 0.65, 1, 1.4);
  box.add(0, F + 0.02, CELL + 0.3, 0.9, 0.02, 1.2, '#ff7a50');

  for (const s of [-1, 1]) { box.add(s * 0.98, 0.75, HALF + 1.66, 0.09, 1.5, 0.09, '#1b2352'); ball.add(s * 0.98, 1.56, HALF + 1.66, 0.09, 0.09, 0.09, '#ffcf70'); }
  box.add(0, 1.42, HALF + 1.66, 2.1, 0.41, 0.07, '#1b2352');

  // daraxtlar, butalar, bolalar
  const blossom = ['#ff9b86', '#ffb59a', '#ffc75f', '#f78fa7'];
  const tree = (x, z, s, k) => { tube.add(x, 0.4 * s, z, 0.07 * s, 0.8 * s, 0.07 * s, '#8a5a3c'); for (const [a, b, c, r] of [[0, 1.2, 0, 0.55], [0.36, 1.0, 0.1, 0.36], [-0.34, 1.05, -0.1, 0.38], [0.05, 1.55, 0.05, 0.36]]) leaf.add(x + a * s, b * s, z + c * s, r * s, r * 0.9 * s, r * s, blossom[(k + (b > 1.1 ? 0 : 1)) % 4], k); };
  [[-4.6, 1.9, 1.05], [-4.5, -1.6, 1.25], [4.65, -0.4, 1.1], [4.4, 2.3, 0.9], [-2.5, 4.5, 0.85], [2.6, 4.45, 0.95], [-2.6, -4.6, 1.2], [1.5, -4.75, 1.1], [3.9, -3.1, 1.2]].forEach(([x, z, s], k) => tree(x, z, s, k));
  for (let i = 0; i < 26; i++) { const a = i * 2.39, r = 4.55 + (i % 5) * 0.16; if (Math.abs(Math.cos(a) * r) > 1.2 || Math.sin(a) < 0) leaf.add(Math.cos(a) * r, 0.08, Math.sin(a) * r, 0.17, 0.13, 0.17, blossom[i % 4], a); }
  [[-0.55, 4.55], [0.5, 4.75], [0.72, 4.45], [-3.2, 4.0], [4.2, 1.1]].forEach(([x, z], k) => person(x, 0.05, z, k, 1.25));

  for (const b of [box, ball, tube, body, leaf]) island.add(b.build()); island.add(pane.build(false), lamp.build(false));
  const s = sign(); s.position.set(0, 1.42, HALF + 1.72); island.add(s); // yo'lak ustidagi darvoza peshtaxtasi

  // tom: skrollda ko'tarilib, xonalarni ochadi
  const roof = new THREE.Group(), tiles = new THREE.MeshStandardMaterial({ color: '#e2683f', roughness: 0.7, flatShading: true });
  const size = (HALF + 0.45) * Math.SQRT2;
  for (let i = 0; i < 6; i++) { const a = 1 - i / 6, b = 1 - (i + 1) / 6 - (i === 5 ? 0 : 0); const m = new THREE.Mesh(new THREE.CylinderGeometry(size * (b + 0.02), size * (a + 0.015), 0.36, 4, 1), tiles); m.rotation.y = Math.PI / 4; m.position.y = 0.18 + i * 0.35; m.castShadow = m.receiveShadow = true; roof.add(m); }
  const star = makeStar(0.62, 0.24); star.position.y = 3.0; star.castShadow = true; roof.add(star); roof.position.y = top + 0.05; island.add(roof);

  // mayda uchar toshlar
  const pebbles = [[-7.6, -1.2, 1.5, 0.9], [7.4, 0.9, -1.8, 0.75], [6.3, -3.4, 3.4, 0.55], [-5.8, -4.4, 3.2, 0.5], [-8.6, 2.4, -4, 0.6]].map(([x, y, z, r], i) => { const m = rock(r, r * 1.5, '#f0c987', i + 1); m.position.set(x, y, z); m.userData.y = y; return m; });

  return { island, roof, star, objects, glow, pebbles, count: n };
}

export function makeClouds(count) {
  const c = document.createElement('canvas'); c.width = 256; c.height = 160;
  const g = c.getContext('2d');
  for (let i = 0; i < 26; i++) { const x = 50 + ((i * 61) % 156), y = 80 + Math.sin(i * 2.3) * 24, r = 26 + ((i * 13) % 26), f = g.createRadialGradient(x, y, 0, x, y, r); f.addColorStop(0, 'rgba(255,255,255,.32)'); f.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = f; g.fillRect(0, 0, 256, 160); }
  const map = new THREE.CanvasTexture(c), group = new THREE.Group(), list = [];
  for (let i = 0; i < count; i++) {
    const m = new THREE.SpriteMaterial({ map, transparent: true, depthWrite: false, opacity: 0.85 }), s = new THREE.Sprite(m), a = i * 2.4, r = 6 + (i % 6) * 2.3;
    s.position.set(Math.cos(a) * r, -4.4 - (i % 4) * 0.9 + (i % 7 === 0 ? 6.5 : 0), Math.sin(a) * r * 0.9 - (i % 7 === 0 ? 14 : 0)); const w = 7 + (i % 5) * 2; s.scale.set(w, w * 0.62, 1);
    s.userData = { x: s.position.x, y: s.position.y, w, seed: i }; group.add(s); list.push(s);
  }
  return { group, list };
}

export function makeStars() {
  const p = []; for (let i = 0; i < 420; i++) { const a = Math.random() * 6.283, e = Math.random() * 1.3 - 0.25, r = 120; p.push(Math.cos(a) * Math.cos(e) * r, Math.sin(e) * r, Math.sin(a) * Math.cos(e) * r); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  return new THREE.Points(g, new THREE.PointsMaterial({ color: 0xffffff, size: 2.2, sizeAttenuation: false, transparent: true, opacity: 0, depthWrite: false }));
}
