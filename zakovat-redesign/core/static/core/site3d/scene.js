// 3D sahna: bitta canvas, skroll bitta qiymatni (p) boshqaradi.
// p = 0 logotip va kitob · 1 fanlar halqasi · 2 telefon · 3 sahifaning oddiy qismi (sahna to'xtaydi)
import * as THREE from './three.module.min.js';
import { createStage, keys } from './stage.js';
import { makeBook, makeDust, makeEnvironment, makeMaterials, makePhone, makeStar, makeSubject, makeTrail, makeZ } from './models.js';

const canvas = document.getElementById('sahna');
const sections = [...document.querySelectorAll('[data-scene]')];
const cards = [...document.querySelectorAll('.subject')];
const chips = [...document.querySelectorAll('.chips-nav button')];
const copies = sections.map((s) => s.querySelector('.copy')).filter(Boolean);
const ringSection = document.getElementById('fanlar');

let active = 0, targetTurn = 0, stage = null;
const n = Math.max(cards.length, 1);

function select(index) {
  const next = ((index % n) + n) % n;
  let d = next - (((active % n) + n) % n); // eng qisqa yo'l bilan buriladi
  if (d > n / 2) d -= n; if (d < -n / 2) d += n;
  active += d; targetTurn = active;
  cards.forEach((c, i) => c.classList.toggle('on', i === next));
  chips.forEach((c, i) => c.setAttribute('aria-pressed', String(i === next)));
  chips[next]?.scrollIntoView({ block: 'nearest', inline: 'center' });
  stage?.redraw();
}
document.documentElement.classList.add('js');
chips.forEach((chip, i) => chip.addEventListener('click', () => select(i)));
document.querySelectorAll('[data-step]').forEach((b) => b.addEventListener('click', () => select(active + Number(b.dataset.step))));
if (cards.length) { cards[0].classList.add('on'); chips[0]?.setAttribute('aria-pressed', 'true'); }

// yonga surish (telefon va sichqoncha): vertikal skrollga xalaqit bermaydi
let startX = null;
ringSection?.addEventListener('pointerdown', (e) => { if (!e.target.closest('button,a,.chips-nav')) startX = e.clientX; });
addEventListener('pointerup', (e) => { if (startX !== null && Math.abs(e.clientX - startX) > 36) select(active + (e.clientX < startX ? 1 : -1)); startX = null; });
addEventListener('pointercancel', () => { startX = null; });

const scrollPosition = () => {
  const tops = sections.map((s) => s.offsetTop), y = scrollY;
  for (let i = 0; i < tops.length - 1; i++) if (y < tops[i + 1]) return i + Math.max(0, (y - tops[i]) / (tops[i + 1] - tops[i]));
  return tops.length - 1;
};

let book, z, star, trail, logo, ring, items, phone, dust, L, p = null, turn = 0, phoneShown = 0;
const mix = THREE.MathUtils.lerp, clamp = THREE.MathUtils.clamp;
const turns = new Array(7).fill(0);

createStage(THREE, {
  canvas, fov: 28, maxRatio: Math.min(2, innerWidth < 700 ? 1.75 : 2),
  setup({ scene, camera, renderer }) {
    camera.position.set(0, 0, 12);
    renderer.toneMappingExposure = 1.05;
    makeMaterials();
    scene.environment = makeEnvironment(renderer);
    scene.environmentIntensity = 0.85;
    const key = new THREE.DirectionalLight(0xfff0d0, 2.2); key.position.set(-4, 7, 7);
    const rim = new THREE.DirectionalLight(0xf0c965, 2.4); rim.position.set(6, 3, -5);
    scene.add(key, rim);

    book = makeBook(); z = makeZ(); star = makeStar(0.62, 0.24); trail = makeTrail(); phone = makePhone(); dust = makeDust(innerWidth < 700 ? 90 : 180);
    logo = new THREE.Group(); logo.add(z, star, trail);
    ring = new THREE.Group();
    items = cards.map((c) => { const holder = new THREE.Group(); holder.add(makeSubject(c.dataset.model)); ring.add(holder); return holder; });
    scene.add(book.group, logo, ring, phone.group, dust);
    document.fonts.load('600 34px Geist').then(() => { phone.redrawFonts(); stage?.redraw(); });
  },
  resize({ width, height, portrait }) {
    const viewW = (5.98 * width) / height;
    L = portrait
      ? { hx: 0, hy: 0.86, hs: Math.min(0.68, viewW / 4), rx: 0, ry: 1.25, r: Math.min(1.12, viewW * 0.37), rs: 0.6, px: 0, py: 1.1, ps: Math.min(0.86, viewW / 3) }
      : { hx: viewW * 0.23, hy: 0.02, hs: Math.min(1.08, viewW / 8.4), rx: viewW * 0.22, ry: 0.35, r: Math.min(2.05, viewW * 0.21), rs: 0.96, px: viewW * 0.22, py: 0, ps: 1.3 };
  },
  frame({ dt, time, pointer, reduced }) {
    const want = scrollPosition(), k = reduced ? 1 : 1 - Math.exp(-dt * 6);
    p = p === null ? want : mix(p, want, k);
    turn = mix(turn, targetTurn, reduced ? 1 : 1 - Math.exp(-dt * 5));
    const t = reduced ? 1.4 : time, lx = pointer.x, ly = pointer.y;
    const intro = reduced ? 1 : 1 - Math.pow(1 - clamp(time / 1.6, 0, 1), 3);

    // kitob: ochiq turadi, fanlarga o'tishda tez varaqlanadi, so'ng telefon oldidan tushib ketadi
    const flip = clamp(p, 0, 1) * 1.5;
    for (let i = 0; i < 7; i++) {
      const base = i > 4 ? 1 : 0;
      const idle = i === 4 && p < 0.05 ? keys((t % 7) / 7, [[0, 0], [0.55, 0], [0.8, 1], [1, 1]]) : 0;
      const f = clamp((flip - 0.12 * (4 - i)) / 0.6, 0, 1);
      turns[i] = base || Math.max(idle, f * f * (3 - 2 * f));
    }
    book.pose(turns, keys(p, [[0, 0.24], [0.9, 0.07], [2, 0.5]]));
    copies.forEach((c, i) => { c.style.opacity = i < 3 ? clamp(1 - (Math.abs(want - i) - 0.16) / 0.3, 0, 1).toFixed(2) : ''; });
    const toRing = keys(p, [[0.1, 0], [0.95, 1]]), leave = keys(p, [[1.1, 0], [1.75, 1]]);
    const bs = mix(L.hs * 0.98, L.rs * 0.72, toRing);
    book.group.visible = p < 1.8;
    book.group.scale.setScalar(bs * mix(0.8, 1, intro));
    book.group.position.set(mix(L.hx, L.rx, toRing), mix(L.hy - 1.32 * L.hs, L.ry - 1.28 * L.rs, toRing) - leave * 5 - (1 - intro) * 0.8, 0);
    book.group.rotation.set(0.42 + ly * 0.06, lx * 0.22 + Math.sin(t * 0.5) * 0.03, 0);

    // logotip: Z va yulduz; skrollda Z kitobga qaytadi, yulduz halqa markaziga uchadi
    const gone = keys(p, [[0.12, 0], [0.6, 1]]);
    logo.visible = p < 2.9;
    logo.position.set(mix(L.hx, L.rx, toRing), mix(L.hy + 0.28 * L.hs, L.ry, toRing) + Math.sin(t * 0.9) * 0.04, 0.1);
    logo.scale.setScalar(L.hs * 1.06 * mix(0.6, 1, intro));
    logo.rotation.set(ly * 0.12, lx * 0.38 + Math.sin(t * 0.45) * 0.13 + (1 - intro) * -1.6, 0);
    z.visible = trail.visible = gone < 0.99;
    z.scale.setScalar(Math.max(0.001, 1 - gone)); z.position.y = -gone * 1.3; z.rotation.y = gone * 2.4;
    trail.scale.setScalar(Math.max(0.001, 1 - gone * 1.4)); trail.position.set(0.98, 1.0, 0.3);
    const toPhone = keys(p, [[1.15, 0], [1.9, 1]]);
    const far = Math.max(0, p - 2);
    star.position.set(mix(1.18, 0, toRing) + toPhone * (L.px + L.ps * 1.12 - L.rx) / (L.hs * 1.06), mix(1.2, 1.62, toRing) + toPhone * (L.py + L.ps * 1.35 - L.ry) / (L.hs * 1.06) + far * 6, mix(0.34, 0, toRing) + toPhone * 0.6);
    star.rotation.set(0, Math.sin(t * 0.8) * 0.3 + toRing * Math.PI * 2, -0.12 + Math.sin(t * 0.6) * 0.05);
    star.scale.setScalar(mix(1, 0.42, toRing) * mix(1, 1.4, toPhone));

    // fanlar halqasi: kitobdan birma-bir ko'tariladi, tanlangani oldinda
    ring.visible = p > 0.3 && p < 1.85;
    ring.position.set(L.rx, L.ry, 0); ring.rotation.set(0.16 + ly * 0.05, lx * 0.08, 0);
    items.forEach((holder, i) => {
      const up = keys(p, [[0.4 + i * 0.045, 0], [0.72 + i * 0.045, 1]]) * (1 - keys(p, [[1.12 + i * 0.03, 0], [1.5 + i * 0.03, 1]]));
      const a = ((i - turn) / n) * Math.PI * 2, front = (Math.cos(a) + 1) / 2, focus = Math.pow(front, 6);
      holder.visible = up > 0.01;
      holder.position.set(Math.sin(a) * L.r * up, mix(-1.2 * L.rs, Math.sin(t * 0.9 + i) * 0.05 + -0.18 * L.rs + (1 - focus) * 0.5 * L.rs + (1 - front) * 0.62 * L.rs, up), Math.cos(a) * L.r * 0.95 * up + focus * 0.5);
      holder.scale.setScalar(Math.max(0.001, up * L.rs * mix(0.46, 1.3, focus)));
      holder.children[0].rotation.set(0, Math.sin(t * 0.7 + i) * 0.35 + lx * 0.25 + (1 - up) * 3, 0);
      holder.children[0].userData.tick?.(t);
    });

    // telefon
    const inn = keys(p, [[1.12, 0], [1.85, 1]]), out = clamp(p - 2, 0, 1);
    phone.group.visible = p > 1.12 && p < 2.98;
    phone.group.position.set(L.px, L.py - (1 - inn) * 6 + out * 6, 0.4);
    phone.group.scale.setScalar(L.ps);
    phone.group.rotation.set(-0.06 + ly * 0.08, mix(2.6, -0.34, inn) + lx * 0.25 + Math.sin(t * 0.6) * 0.05, 0.05);
    phoneShown = p > 1.4 ? Math.min(4, reduced ? 4 : phoneShown + dt * 2.1) : 0;
    phone.draw(Math.floor(phoneShown));

    dust.rotation.y = lx * 0.05; dust.position.y = ((t * 0.05) % 1) + p * 0.6;
  },
}).then((s) => { stage = s; addEventListener('scroll', () => stage?.redraw(), { passive: true }); });
