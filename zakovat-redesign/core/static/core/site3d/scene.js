// Sahna: osmondagi orol. Skroll kamerani boshqaradi (q):
// 0 — orol · 1 — tom ko'tarilgan, xonalar tepadan · 2..n+1 — har bir xona ichi · n+2 — telefon · n+3 — oddiy sahifa
import * as THREE from './three.module.min.js';
import { createStage, keys, screenPoint } from './stage.js';
import { makeEnvironment, makeMaterials, makePhone } from './models.js';
import { HALF, makeClouds, makeStars, makeWorld, roomCenter } from './world.js';

const root = document.documentElement, $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
root.classList.add('js');
const tour = $('#fanlar'), parents = $('#ota-onaga'), page = $('#savollar'), hero = $('#bosh');
const cards = $$('.room'), chips = $$('.chips-nav button'), pins = $$('.pin'), subjects = $$('.room[data-model]').map((c) => ({ model: c.dataset.model, name: c.dataset.name }));
const n = Math.min(subjects.length, 8), { lerp: mix, clamp, smoothstep } = THREE.MathUtils;
let stage = null, shown = -1;

// --- skroll → q va orqaga
const walk = () => Math.max(1, tour.offsetHeight - innerHeight);
function position() {
  const y = scrollY, a = tour.offsetTop, b = a + walk(), c = parents.offsetTop, d = page.offsetTop;
  if (y < a) return y / a;
  if (y < b) return 1 + ((y - a) / walk()) * n;
  if (y < c) return n + 1 + (y - b) / (c - b);
  return n + 2 + clamp((y - c) / (d - c), 0, 1);
}
const goTo = (i) => scrollTo({ top: tour.offsetTop + ((i + 1) / n) * walk(), behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
chips.forEach((b, i) => b.addEventListener('click', () => goTo(i)));
pins.forEach((b, i) => b.addEventListener('click', () => goTo(i)));

function show(index) { // 0 — kirish kartasi, 1.. — fan kartasi
  if (index === shown) return; shown = index;
  cards.forEach((c, i) => { c.classList.toggle('on', i === index); c.inert = i !== index; });
  chips.forEach((c, i) => c.setAttribute('aria-pressed', String(i === index - 1)));
  const chip = chips[index - 1], bar = chip?.parentElement; if (bar) bar.scrollTo({ left: chip.offsetLeft - bar.clientWidth / 2 + chip.offsetWidth / 2, behavior: 'smooth' });
}
show(0);

// --- Tong / Tun
const hour = new Date().getHours();
let night = hour < 6 || hour >= 18 ? 1 : 0, k = 0, surge = 0; // sahifa tongda ochiladi, kechqurun kirganlarga ko'z oldida tun tushadi
const buttons = $$('[data-time]');
const paint = () => { root.style.setProperty('--k', k.toFixed(3)); };
const press = () => buttons.forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.time) === night)));
buttons.forEach((b) => b.addEventListener('click', () => { const v = Number(b.dataset.time); if (v !== night) { night = v; surge = 1; press(); stage?.redraw(); } }));
press(); paint();

// --- kamera holatlari
const pose = (pos, look, fov, sx = 0, sy = 0) => ({ pos, look, fov, sx, sy });
const V = (x, y, z) => new THREE.Vector3(x, y, z);
let P = [], portrait = false, world, clouds, stars, phone, sun, sky, bulbs, q = null, popped = 0, roofUp = null;

function layout(w, h) {
  portrait = w < h * 0.95; const a = w / h;
  const fit = (size) => size / (2 * Math.tan((14 * Math.PI) / 180) * Math.min(a, 1.75)); // shu kenglik sig'adigan masofa
  const around = (dist, az, el, y) => V(Math.sin(az) * Math.cos(el) * dist, y + Math.sin(el) * dist, Math.cos(az) * Math.cos(el) * dist);
  P = [
    pose(around(portrait ? fit(13.2) : Math.max(32, fit(21)), 0.5, 0.27, 0), V(0, portrait ? -0.6 : 0.2, 0), 28, 0, portrait ? -0.01 : -0.15),
    pose(around(portrait ? fit(10.8) : 25.5, 0.42, 0.95, 0), V(0, 0.2, 0), 28, portrait ? 0 : 0.17, portrait ? 0.17 : 0),
  ];
  for (let i = 0; i < n; i++) { const c = roomCenter(i); P.push(pose(V(c.x + (portrait ? 0 : 0.3), 3.0, c.z + 1.95), V(c.x, 0.42, c.z - 0.5), portrait ? 63 : 44, portrait ? 0 : 0.17, portrait ? 0.19 : 0.02)); }
  const far = portrait ? fit(17) : 34;
  P.push(pose(around(far, -0.6, 0.2, 0), V(0, 0.5, 0), 28, portrait ? 0 : 0.17, portrait ? 0.14 : 0), pose(around(far * 1.1, -0.9, 0.16, 0), V(0, -2, 0), 28, portrait ? 0 : 0.17, portrait ? 0.14 : 0));
}

const A = V(0, 0, 0), B = V(0, 0, 0), tmp = V(0, 0, 0), day = new THREE.Color(), nightC = new THREE.Color();
const colorOf = (target, d, nn) => target.copy(day.set(d)).lerp(nightC.set(nn), k);

createStage(THREE, {
  canvas: $('#sahna'), fov: 28, near: 0.08, far: 260, maxRatio: innerWidth < 700 ? 1.75 : 2, toneMapping: THREE.NeutralToneMapping,
  setup({ scene, camera, renderer }) {
    return document.fonts.load('600 60px "Bricolage Grotesque"').catch(() => {}).then(() => {
      renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.shadowMap.autoUpdate = false;
      makeMaterials(); scene.environment = makeEnvironment(renderer);
      world = makeWorld(subjects); clouds = makeClouds(innerWidth < 700 ? 18 : 30); stars = makeStars(); phone = makePhone();
      scene.add(world.island, ...world.pebbles, clouds.group, stars, camera); camera.add(phone.group);
      sun = new THREE.DirectionalLight(0xffffff, 3); sun.position.set(7, 12, 9); sun.castShadow = true; sun.shadow.mapSize.setScalar(innerWidth < 700 ? 1536 : 2048);
      Object.assign(sun.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8, near: 1, far: 34 }); sun.shadow.normalBias = 0.03; sun.shadow.bias = -0.0004;
      sky = new THREE.HemisphereLight(0xffffff, 0xe8b98a, 1);
      bulbs = [-1, 0, 1].map((c) => { const l = new THREE.PointLight(0xffd09a, 0, 6.5, 1.4); l.position.set(c * 2.4, 2.1, 0.2); return l; });
      world.island.add(sun, sun.target, ...bulbs); scene.add(sky);
      phone.redrawFonts();
    });
  },
  resize({ width, height }) { layout(width, height); },
  frame({ dt, time, pointer, reduced, camera, renderer, scene, width, height }) {
    const want = position(), ease = (s) => (reduced ? 1 : 1 - Math.exp(-dt * s)), t = reduced ? 2 : time;
    q = q === null ? want : mix(q, want, ease(5.5));
    if (k !== night) { k = Math.abs(night - k) < 0.004 || reduced ? night : mix(k, night, ease(2.6)); paint(); }
    surge = reduced ? 0 : Math.max(0, surge - dt / 1.7); const fog = Math.sin(surge * Math.PI);

    // kamera: ikki holat orasida; xonadan xonaga devor ustidan sakrab o'tadi
    const i = clamp(Math.floor(q), 0, P.length - 2), f = smoothstep(clamp((q - i - 0.14) / 0.72, 0, 1), 0, 1), a = P[i], b = P[i + 1], inside = i >= 2 && i <= n;
    A.copy(a.pos).lerp(b.pos, f); B.copy(a.look).lerp(b.look, f);
    if (inside) { const hop = Math.sin(f * Math.PI); A.y += hop * 0.7; A.z += hop * 0.5; }
    const near = clamp(q - 1.5, 0, 1) * clamp(n + 1.5 - q, 0, 1); // xona ichida sichqoncha ta'siri kichikroq
    camera.position.copy(A).add(tmp.set(pointer.x * mix(1.7, 0.1, near), -pointer.y * mix(0.9, 0.05, near), 0));
    camera.lookAt(B); camera.fov = mix(a.fov, b.fov, f);
    camera.setViewOffset(width, height, -mix(a.sx, b.sx, f) * width, mix(a.sy, b.sy, f) * height, width, height);

    // tom ochiladi
    const lift = keys(q, [[0.12, 0], [0.8, 1]]) * (1 - keys(q, [[n + 1.25, 0], [n + 1.8, 1]]));
    world.roof.position.y = 1.32 + lift * lift * 17; world.roof.rotation.y = lift * 0.5; world.roof.visible = lift < 0.97; world.star.rotation.y = t * 0.8;
    const open = lift > 0.12; if (open !== roofUp) { roofUp = open; world.roof.traverse((m) => { m.castShadow = !open; }); renderer.shadowMap.needsUpdate = true; }
    world.island.position.y = Math.sin(t * 0.6) * 0.1 * (1 - near) - fog * 1.6;
    world.pebbles.forEach((m, j) => { m.position.y = m.userData.y + Math.sin(t * 0.7 + j * 1.9) * 0.22; m.rotation.y = t * 0.06 + j; });
    world.objects.forEach((o, j) => { const on = 1 - clamp(Math.abs(q - 2 - j), 0, 1); o.rotation.y = Math.sin(t * 0.7 + j) * 0.4 + pointer.x * 0.3 * on; o.position.y = 0.6 + Math.sin(t * 1.1 + j) * 0.025; o.userData.tick?.(t); });

    // yorug'lik: tong ↔ tun
    colorOf(sun.color, '#fff0d8', '#8fa4ff'); sun.intensity = mix(3.1, 0.55, k); colorOf(sky.color, '#dcebff', '#4a5aa8'); colorOf(sky.groundColor, '#f0c79a', '#2a2350'); sky.intensity = mix(0.95, 0.75, k);
    scene.environmentIntensity = mix(0.5, 0.2, k); bulbs.forEach((l) => { l.intensity = k * 8.5; }); world.glow.emissiveIntensity = mix(0.05, 1.6, k);
    stars.material.opacity = k * 0.85; renderer.toneMappingExposure = mix(1.02, 1.12, k);
    clouds.list.forEach((s, j) => { const u = s.userData; s.position.x = u.x + Math.sin(t * 0.05 + j) * 1.2; s.position.y = u.y + fog * (4.6 + (j % 5)); s.material.opacity = mix(0.85, 0.42, k) + fog * 0.4; colorOf(s.material.color, j % 3 ? '#ffffff' : '#ffeedd', '#7f8ad0'); s.scale.set(u.w * (1 + fog * 0.7), u.w * 0.62 * (1 + fog * 0.7), 1); });

    // telefon kameraga biriktirilgan, orqada orol ko'rinib turadi
    const inn = keys(q, [[n + 1.25, 0], [n + 1.95, 1]]), out = clamp(q - n - 2, 0, 1); phone.group.visible = inn > 0.001 && out < 0.99;
    phone.group.position.set(0, (inn - 1) * 6.5 + out * 6, -12 / (portrait ? 0.92 : 1.12)); phone.group.rotation.set(-0.05 + pointer.y * 0.08, mix(2.6, -0.32, inn) + pointer.x * 0.22 + Math.sin(t * 0.6) * 0.05, 0.05); phone.group.scale.setScalar(portrait ? Math.min(0.95, (width / height) * 2) : 1.25);
    popped = q > n + 1.55 ? (reduced ? 4 : Math.min(4, popped + dt * 2)) : 0; phone.draw(Math.floor(popped));

    // matnlar
    hero.style.setProperty('--show', clamp(1 - (want - 0.1) / 0.35, 0, 1).toFixed(2));
    parents.style.setProperty('--show', clamp(1 - (Math.abs(want - n - 2) - 0.2) / 0.35, 0, 1).toFixed(2));
    show(clamp(Math.round(want - 1), 0, n));
    const pin = clamp(1 - (Math.abs(q - 1) - 0.12) / 0.16, 0, 1); root.style.setProperty('--pins', pin.toFixed(2));
    if (pin > 0) { camera.updateMatrixWorld(); pins.slice(0, n).forEach((el, j) => { tmp.copy(roomCenter(j)).setY(0.95); tmp.y += world.island.position.y; const s = screenPoint({ camera, width, height }, tmp); el.style.transform = `translate(${s.x.toFixed(1)}px, ${s.y.toFixed(1)}px) translate(-50%, -50%)`; el.inert = pin < 0.5; }); }
    else pins.forEach((el) => { el.inert = true; });
  },
}).then((s) => {
  stage = s;
  // 3D ishlamasa ham skroll fan kartalarini almashtiradi
  const onScroll = () => { if (stage && !stage.lost) stage.redraw(); else show(clamp(Math.round(position() - 1), 0, n)); };
  addEventListener('scroll', onScroll, { passive: true });
});
