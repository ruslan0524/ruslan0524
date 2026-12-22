// Ancient Egypt, 10 s, 9:16. Three shots; window.renderAt(t) draws the frame of second t.
import * as THREE from 'three';
import { Water } from 'three/addons/objects/Water.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const q = new URLSearchParams(location.search), W = +(q.get('w') || 1080), H = Math.round(W * 16 / 9);
let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const V = (x, y, z) => new THREE.Vector3(x, y, z), lerp = (a, b, k) => a + (b - a) * k, smooth = (k) => k * k * (3 - 2 * k), clamp = (x) => Math.min(1, Math.max(0, x));

const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
renderer.setSize(W, H); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.92;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(42, W / H, 0.1, 9000);
scene.fog = new THREE.FogExp2(0xd8935a, 0.0007);

// ---------- shared look: sun-coloured haze and procedural surfaces, patched into every material
const U = { uT: { value: 0 }, uSun: { value: V(0, 1, 0) }, uSunV: { value: V(0, 1, 0) } };
const NOISE = `
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vn(p);p=p*2.03+17.1;a*=.5;}return s;}`;
const SURFACE = {
  sand: { col: `float n=fbm(vW.xz*.05);float g=fbm(vW.xz*3.);diffuseColor.rgb*=mix(vec3(.74,.62,.5),vec3(1.12,1.04,.95),n)*(.86+.28*g);`,
    bump: `(sin(vW.x*2.1+vW.z*3.4+5.*fbm(vW.xz*.22))*.030*fbm(vW.xz*.09)+fbm(vW.xz*5.)*.035)` },
  blocks: { col: `float r=floor(vW.y/BH);vec2 b=vec2(((abs(vN.x)>abs(vN.z))?vW.z:vW.x)/(BH*1.7)+mod(r,2.)*.5+h21(vec2(r,3.))*.4,vW.y/BH);
      float id=h21(floor(b)+r*.37);vec2 e=min(fract(b),1.-fract(b));float gap=smoothstep(.0,.05,min(e.x*1.7,e.y));
      diffuseColor.rgb*=(.90+.14*id)*mix(.62,1.,gap)*(.80+.35*fbm(vW.xy*.35+vW.z*.31));`,
    bump: `(fbm(vW.xy*1.3+vW.z)*.10)` },
  stone: { col: `diffuseColor.rgb*=.72+.5*fbm(vW.xy*1.1+vW.z*1.3);`, bump: `(fbm(vW.xy*4.+vW.z*3.)*.03)` },
  wood: { col: `diffuseColor.rgb*=.65+.6*fbm(vec2(vW.x*1.2+vW.z*1.2,vW.y*9.));`, bump: `(fbm(vec2(vW.x+vW.z,vW.y*9.))*.02)` },
  none: { col: '', bump: '' },
};
function dress(mat, kind = 'none', bh = 1) {
  const s = SURFACE[kind], prev = mat.onBeforeCompile;
  mat.onBeforeCompile = (sh, r) => {
    prev?.call(mat, sh, r); Object.assign(sh.uniforms, U);
    if (!mat.isShaderMaterial) {
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;varying vec3 vN;')
        .replace('#include <project_vertex>', `#include <project_vertex>
        {vec4 w=vec4(transformed,1.);vec3 n=objectNormal;
        #ifdef USE_INSTANCING
        w=instanceMatrix*w;n=mat3(instanceMatrix)*n;
        #endif
        vW=(modelMatrix*w).xyz;vN=normalize(mat3(modelMatrix)*n);}`);
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vW;varying vec3 vN;uniform float uT;\n#define BH ${bh.toFixed(2)}\n${NOISE}`)
        .replace('#include <color_fragment>', `#include <color_fragment>\n{${s.col}}`);
      if (s.bump) sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        {float hh=${s.bump};vec3 p=-vViewPosition;vec3 dx=dFdx(p),dy=dFdy(p);vec3 R1=cross(dy,normal),R2=cross(normal,dx);float det=dot(dx,R1);
        vec3 gr=sign(det)*(dFdx(hh)*R1+dFdy(hh)*R2);float fade=exp(-length(p)*.012);normal=normalize(abs(det)*normal-gr*fade);}`);
    }
    // haze: warmer and brighter towards the sun
    sh.vertexShader = sh.vertexShader.replace('#include <fog_pars_vertex>', '#include <fog_pars_vertex>\nvarying vec3 vFV;').replace('#include <fog_vertex>', '#include <fog_vertex>\nvFV=mvPosition.xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <fog_pars_fragment>', '#include <fog_pars_fragment>\nvarying vec3 vFV;uniform vec3 uSunV;')
      .replace('#include <fog_fragment>', `{float ff=1.-exp(-fogDensity*vFogDepth);float sd=max(dot(normalize(vFV),uSunV),0.);
        vec3 fc=fogColor*(.62+.45*pow(sd,6.))+vec3(1.,.58,.24)*.45*pow(sd,40.);gl_FragColor.rgb=mix(gl_FragColor.rgb,fc,clamp(ff,0.,1.));}`);
  };
  mat.customProgramCacheKey = () => kind + bh + mat.type; mat.userData.dressed = true; return mat;
}
const M = (color, kind, bh, extra = {}) => dress(new THREE.MeshStandardMaterial({ color, roughness: 0.92, ...extra }), kind, bh);
const mats = {
  sand: M(0xd9a566, 'sand'), lime: M(0xf1dfc0, 'blocks', 2.2, { roughness: 0.62 }), core: M(0xd2a871, 'blocks', 3.2), wall: M(0xd9ae76, 'blocks', 1.4),
  stone: M(0xcf9f69, 'stone'), gold: M(0xffb93a, 'none', 1, { metalness: 1, roughness: 0.26, emissive: 0xc87410, emissiveIntensity: 0.75 }),
  wood: M(0x7a4a26, 'wood'), dark: M(0x3c2414, 'wood'), sail: M(0xf3dcb4, 'none', 1, { side: THREE.DoubleSide, emissive: 0xb06a2c, emissiveIntensity: 0.32 }),
  leaf: M(0x587a33, 'none', 1, { side: THREE.DoubleSide, emissive: 0x2a3510, emissiveIntensity: 0.4 }), reed: M(0x7d8f43, 'none', 1, { side: THREE.DoubleSide }),
  skin: M(0x8a5232), linen: M(0xf4ead6), black: M(0x17100c), blue: M(0x24518f), red: M(0xa8361f, 'none', 1, { side: THREE.DoubleSide, emissive: 0x4a1208, emissiveIntensity: 0.5 }),
};
const mesh = (g, m, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; return o; };

// ---------- sky
const skyMat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: U,
  vertexShader: 'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader: `varying vec3 d;uniform vec3 uSun;uniform float uT;${NOISE}
  void main(){vec3 n=normalize(d);float h=max(n.y,0.);float s=max(dot(n,uSun),0.);
  vec3 c=mix(vec3(.86,.48,.20),vec3(.70,.43,.29),smoothstep(0.,.12,h));c=mix(c,vec3(.17,.30,.47),smoothstep(.07,.40,h));c=mix(c,vec3(.05,.12,.28),smoothstep(.35,.9,h));
  vec2 p=n.xz/(n.y+.16)*1.5+uT*.012;float cl=smoothstep(.50,.86,fbm(p*vec2(.9,2.6)+fbm(p*1.6)));
  c=mix(c,vec3(.98,.60,.36)*(.80+1.1*pow(s,8.)),cl*.66*smoothstep(.03,.22,h));
  c+=vec3(1.,.60,.26)*(.55*pow(s,6.)+.9*pow(s,60.))+vec3(1.,.86,.6)*14.*smoothstep(.99965,.9998,s);
  gl_FragColor=vec4(c,1.);}` });
const sky = new THREE.Mesh(new THREE.SphereGeometry(8000, 48, 32), skyMat); scene.add(sky);
const sunL = new THREE.DirectionalLight(0xffc583, 4.6); sunL.castShadow = true; sunL.shadow.mapSize.set(4096, 4096); sunL.shadow.bias = -0.0004; sunL.shadow.normalBias = 0.12; scene.add(sunL, sunL.target);
scene.add(new THREE.HemisphereLight(0x9fb6dc, 0xc98a50, 1.15));
const env = new THREE.PMREMGenerator(renderer);

// ---------- land
const N2 = (() => { const p = new Float32Array(65536).map(() => rnd()); const g = (x, y) => p[((x & 255) << 8) | (y & 255)];
  return (x, y) => { const i = Math.floor(x), j = Math.floor(y), u = smooth(x - i), v = smooth(y - j); return lerp(lerp(g(i, j), g(i + 1, j), u), lerp(g(i, j + 1), g(i + 1, j + 1), u), v); }; })();
const riverX = (z) => (z < 0 ? -(z * z) / 1500 : 0), HALF = 26;
const dune = (x, z) => { const a = N2(x * 0.012 + 40, z * 0.018 + 40), b = N2(x * 0.04 + 90, z * 0.05 + 90); return Math.pow(1 - Math.abs(2 * a - 1), 2) * 11 + b * 2.2; };
const landA = (x, z) => { const d = Math.abs(x - riverX(z)) - HALF; return d < 0 ? Math.max(-4, d * 0.35) : Math.min(d * 0.16, 2.6) + dune(x, z) * clamp((d - 30) / 90); };
function ground(fn, cx, cz, w, d, nx, nz) {
  const g = new THREE.PlaneGeometry(w, d, nx, nz); g.rotateX(-Math.PI / 2); const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setY(i, fn(p.getX(i) + cx, p.getZ(i) + cz)); g.computeVertexNormals();
  const m = mesh(g, mats.sand, cx, 0, cz); m.castShadow = false; return m;
}
const place = (o, x, y, z, ry = 0, s = 1) => { o.position.set(x, y, z); o.rotation.y = ry; o.scale.setScalar(s); return o; };

// ---------- pyramids with polished casing and a golden capstone
function pyramid(base, height, cap = 0.1) {
  const g = new THREE.Group(), face = (b, h, y0) => { const c = new THREE.ConeGeometry(b / Math.SQRT2, h, 4, 1).toNonIndexed(); c.rotateY(Math.PI / 4); c.translate(0, h / 2 + y0, 0); c.computeVertexNormals(); return c; };
  g.add(mesh(face(base, height, 0), mats.lime)); g.add(mesh(face(base * cap * 1.012, height * cap * 1.01, height * (1 - cap)), mats.gold)); return g;
}
// ---------- palms
const palmParts = (() => {
  const curve = new THREE.CatmullRomCurve3([V(0, 0, 0), V(0.35, 3, 0), V(0.9, 6.2, 0.2), V(1.7, 9.2, 0.3)]);
  const trunk = new THREE.TubeGeometry(curve, 14, 0.24, 7); const leaves = [];
  for (let i = 0; i < 17; i++) {
    const a = i * 2.399, up = 0.95 - i * 0.085, L = 3.9 + rnd() * 0.8;
    for (const side of [-1, 1]) {
      const n = 13, pos = [], idx = [];
      for (let k = 0; k <= n; k++) { const t = k / n, x = L * t * (1 - 0.1 * t), y = up * L * t * 0.75 - 2.9 * t * t, w = 0.62 * Math.sin(Math.PI * Math.min(1, t * 0.93 + 0.07)) * (k % 2 ? 1 : 0.5); pos.push(x, y, 0, x + 0.18, y - w * 0.55, side * w); if (k < n) { const b = k * 2; idx.push(b, b + 1, b + 2, b + 1, b + 3, b + 2); } }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.rotateY(a); g.translate(1.7, 9.2, 0.3); g.computeVertexNormals(); leaves.push(g);
    }
  }
  return [trunk, mergeGeometries(leaves)];
})();
function palms(list) {
  const g = new THREE.Group();
  palmParts.forEach((geo, k) => { const im = new THREE.InstancedMesh(geo, k ? mats.leaf : mats.wood, list.length); im.castShadow = im.receiveShadow = true; im.frustumCulled = false; g.add(im); });
  g.userData.sway = (t) => { const d = new THREE.Object3D(); list.forEach(([x, y, z, r, s], i) => { d.position.set(x, y, z); d.rotation.set(Math.sin(t * 1.1 + i) * 0.018, r, Math.sin(t * 0.9 + i * 2) * 0.022); d.scale.setScalar(s); d.updateMatrix(); g.children.forEach((m) => m.setMatrixAt(i, d.matrix)); }); g.children.forEach((m) => { m.instanceMatrix.needsUpdate = true; }); };
  g.userData.sway(0); return g;
}
function reeds(list) {
  const p = []; for (let i = 0; i < 16; i++) { const a = rnd() * 6.28, r = rnd() * 0.6, h = 1.4 + rnd() * 1.5, x = Math.cos(a) * r, z = Math.sin(a) * r, l = Math.cos(a) * 0.5; p.push(x - 0.045, 0, z, x + 0.045, 0, z, x + l, h, z + Math.sin(a) * 0.5); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.computeVertexNormals();
  const im = new THREE.InstancedMesh(g, mats.reed, list.length), d = new THREE.Object3D(); im.frustumCulled = false; im.castShadow = true;
  list.forEach(([x, y, z, s], i) => { d.position.set(x, y, z); d.rotation.y = rnd() * 6; d.scale.setScalar(s); d.updateMatrix(); im.setMatrixAt(i, d.matrix); }); return im;
}
// ---------- people in linen
function person(o = {}) {
  const g = new THREE.Group(), sk = mats.skin, li = mats.linen, legs = [], arms = [];
  for (const s of [-1, 1]) { const L = new THREE.Group(); L.position.set(s * 0.1, 0.92, 0); L.add(mesh(new THREE.CapsuleGeometry(0.07, 0.74, 4, 8), sk, 0, -0.45, 0)); L.add(mesh(new THREE.BoxGeometry(0.1, 0.06, 0.25), sk, 0, -0.89, 0.06)); g.add(L); legs.push(L); }
  g.add(mesh(new THREE.LatheGeometry([[0.27, 0], [0.24, 0.25], [0.18, 0.5], [0.165, 0.56]].map((a) => new THREE.Vector2(...a)), 14), li, 0, 0.5, 0));
  const torso = mesh(new THREE.CapsuleGeometry(0.165, 0.34, 6, 12), o.robe ? li : sk, 0, 1.26, 0); torso.scale.set(1.12, 1, 0.72); g.add(torso);
  g.add(mesh(new THREE.TorusGeometry(0.15, 0.045, 6, 16).rotateX(Math.PI / 2), mats.gold, 0, 1.5, 0));
  g.add(mesh(new THREE.SphereGeometry(0.115, 14, 12), sk, 0, 1.73, 0)); const hair = mesh(new THREE.SphereGeometry(0.14, 14, 10, 0, 6.3, 0, 1.9), mats.black, 0, 1.75, -0.015); if (!o.bald) g.add(hair);
  for (const s of [-1, 1]) { const A = new THREE.Group(); A.position.set(s * 0.24, 1.46, 0); A.add(mesh(new THREE.CapsuleGeometry(0.048, 0.52, 4, 8), sk, 0, -0.29, 0)); g.add(A); arms.push(A); }
  if (o.staff) { const st = mesh(new THREE.CylinderGeometry(0.022, 0.022, 2.5, 6), mats.wood, 0.42, 1.25, 0.28); g.add(st); g.add(mesh(new THREE.SphereGeometry(0.09, 12, 10), mats.gold, 0.42, 2.52, 0.28)); }
  g.userData.walk = (t, ph = 0) => { const a = Math.sin(t * 5.4 + ph); legs[0].rotation.x = a * 0.42; legs[1].rotation.x = -a * 0.42; arms[0].rotation.x = -a * 0.32; arms[1].rotation.x = o.staff ? -0.75 : a * 0.32; g.position.y = (g.userData.y || 0) + Math.abs(Math.cos(t * 5.4 + ph)) * 0.035; };
  return g;
}
// ---------- Nile boat: papyrus-shaped hull, square sail, steering oar, crew
function boat(stripe) {
  const g = new THREE.Group(), n = 30, m = 12, pos = [], idx = [], L = 13;
  for (let i = 0; i <= n; i++) for (let j = 0; j <= m; j++) { const t = i / n * 2 - 1, a = Math.PI * (j / m), w = 1.75 * Math.pow(1 - Math.pow(Math.abs(t), 2.6), 0.75) + 0.05, keel = 2.9 * Math.pow(Math.abs(t), 3.2), dp = 1.15 * (1 - 0.65 * Math.abs(t)); pos.push(t * L / 2, 0.75 + keel - Math.sin(a) * dp, Math.cos(a) * w); }
  for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = i * (m + 1) + j; idx.push(a, a + 1, a + m + 1, a + 1, a + m + 2, a + m + 1); }
  const h = new THREE.BufferGeometry(); h.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); h.setIndex(idx); h.computeVertexNormals(); const hm = mats.wood.clone(); hm.side = THREE.DoubleSide; dress(hm, 'wood'); g.add(mesh(h, hm));
  const deck = mesh(new THREE.CircleGeometry(1, 32).rotateX(-Math.PI / 2), mats.wood, 0, 0.62, 0); deck.scale.set(4.9, 1, 1.55); g.add(deck);
  for (const s of [-1, 1]) g.add(mesh(new THREE.TorusGeometry(0.42, 0.12, 8, 16, 3.6), mats.gold, s * 6.55, 3.75, 0));
  g.add(mesh(new THREE.CylinderGeometry(0.09, 0.13, 9.6, 8), mats.dark, 0.6, 5.3, 0));
  for (const y of [9.4, 3.1]) g.add(mesh(new THREE.CylinderGeometry(0.06, 0.06, 7.6, 6).rotateX(Math.PI / 2), mats.dark, 0.72, y, 0));
  const c = document.createElement('canvas'); c.width = c.height = 512; const x = c.getContext('2d'); x.fillStyle = '#f2ddb6'; x.fillRect(0, 0, 512, 512); x.fillStyle = stripe; x.fillRect(0, 0, 512, 34); x.fillRect(0, 478, 512, 34);
  x.strokeStyle = 'rgba(120,80,40,.28)'; x.lineWidth = 2; for (let i = 1; i < 8; i++) { x.beginPath(); x.moveTo(i * 64, 0); x.lineTo(i * 64, 512); x.stroke(); }
  x.beginPath(); x.arc(256, 215, 62, 0, 7); x.fill(); for (const s of [-1, 1]) for (let k = 0; k < 9; k++) { x.beginPath(); x.moveTo(256 + s * 66, 200 + k * 7); x.quadraticCurveTo(256 + s * 150, 176 + k * 13, 256 + s * (232 - k * 11), 196 + k * 17); x.lineWidth = 7; x.strokeStyle = stripe; x.stroke(); }
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8; const sm = mats.sail.clone(); sm.map = tex; sm.emissiveMap = tex; dress(sm);
  const sg = new THREE.PlaneGeometry(7.2, 6.2, 22, 18).rotateY(Math.PI / 2), base = sg.attributes.position.array.slice(), sail = mesh(sg, sm, 0.75, 6.25, 0); g.add(sail);
  g.add(mesh(new THREE.BoxGeometry(2.2, 1.5, 1.7), mats.red, -2.5, 1.4, 0)); g.add(mesh(new THREE.CylinderGeometry(0.06, 0.06, 5, 6).rotateZ(0.7), mats.dark, -5.6, 1.9, 1.1));
  const crew = [[-4.4, 0.3], [2.4, -0.4], [3.6, 0.35], [-0.6, 0.6]].map(([px, pz], i) => { const p = person({ robe: i === 1, staff: i === 1 }); p.position.set(px, 0.66, pz); p.rotation.y = Math.PI / 2; g.add(p); return p; });
  g.userData.tick = (t) => { const p = sg.attributes.position; for (let i = 0; i < p.count; i++) { const y = base[i * 3 + 1] / 3.1, z = base[i * 3 + 2] / 3.6; p.setX(i, (1 - z * z) * (1 - y * y * 0.8) * (1.15 + 0.12 * Math.sin(t * 2.1)) + 0.07 * Math.sin(z * 7 + y * 4 - t * 6) * (1 - y * 0.5)); } p.needsUpdate = true; sg.computeVertexNormals(); g.rotation.x = Math.sin(t * 1.2) * 0.025; g.rotation.z = Math.sin(t * 0.9) * 0.012; crew.forEach((c2, i) => { c2.rotation.z = Math.sin(t * 1.4 + i) * 0.02; }); };
  return g;
}
// ---------- sphinx, obelisk, temple gate
function glyphs(w, h, cols, bg) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.fillStyle = bg; x.fillRect(0, 0, w, h); const cw = w / cols; x.lineCap = 'round';
  const G = [(s) => { x.beginPath(); x.ellipse(0, -s * 0.22, s * 0.13, s * 0.19, 0, 0, 7); x.moveTo(0, -s * 0.03); x.lineTo(0, s * 0.42); x.moveTo(-s * 0.24, s * 0.04); x.lineTo(s * 0.24, s * 0.04); x.stroke(); },
    (s) => { for (let k = -1; k < 2; k++) { x.beginPath(); for (let i = 0; i <= 8; i++) x.lineTo((i / 8 - 0.5) * s * 0.75, k * s * 0.17 + (i % 2 ? -1 : 1) * s * 0.05); x.stroke(); } },
    (s) => { x.beginPath(); x.moveTo(-s * 0.36, 0); x.quadraticCurveTo(0, -s * 0.34, s * 0.36, 0); x.quadraticCurveTo(0, s * 0.24, -s * 0.36, 0); x.moveTo(-s * 0.05, s * 0.13); x.lineTo(-s * 0.12, s * 0.38); x.stroke(); x.beginPath(); x.arc(0, -s * 0.03, s * 0.09, 0, 7); x.fill(); },
    (s) => { x.beginPath(); x.moveTo(-s * 0.3, s * 0.3); x.quadraticCurveTo(-s * 0.2, -s * 0.2, s * 0.05, -s * 0.24); x.arc(s * 0.12, -s * 0.26, s * 0.09, 3, 7.5); x.quadraticCurveTo(s * 0.22, s * 0.15, -s * 0.3, s * 0.3); x.fill(); x.beginPath(); x.moveTo(0, s * 0.12); x.lineTo(0, s * 0.4); x.lineTo(s * 0.12, s * 0.4); x.stroke(); },
    (s) => { x.beginPath(); x.arc(0, 0, s * 0.24, 0, 7); x.stroke(); x.beginPath(); x.arc(0, 0, s * 0.06, 0, 7); x.fill(); }, (s) => { x.strokeRect(-s * 0.3, -s * 0.1, s * 0.6, s * 0.22); }];
  for (let i = 0; i < cols; i++) { x.strokeStyle = x.fillStyle = 'rgba(70,36,14,.55)'; x.lineWidth = cw * 0.03; x.beginPath(); x.moveTo(i * cw, 0); x.lineTo(i * cw, h); x.stroke(); x.strokeStyle = x.fillStyle = 'rgba(70,36,14,.85)'; x.lineWidth = cw * 0.07; for (let y = cw * 0.6; y < h; y += cw * 0.95) { x.save(); x.translate((i + 0.5) * cw, y); G[Math.floor(rnd() * G.length)](cw * 0.95); x.restore(); } }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
const carved = (cols, w = 1024, h = 2048) => { const t = glyphs(w, h, cols, '#dcae76'); const m = new THREE.MeshStandardMaterial({ map: t, bumpMap: t, bumpScale: 3, roughness: 0.9 }); return dress(m, 'stone'); };
function sphinx() {
  const g = new THREE.Group(), s = mats.stone, sph = (r, x, y, z, a, b, c) => { const o = mesh(new THREE.SphereGeometry(r, 26, 20), s, x, y, z); o.scale.set(a, b, c); g.add(o); return o; };
  g.add(mesh(new THREE.BoxGeometry(2.1, 1.3, 5.6), mats.wall, 0, 0.65, 0));
  const body = mesh(new THREE.CapsuleGeometry(0.62, 2.5, 8, 20).rotateX(Math.PI / 2), s, 0, 1.95, -0.4); body.scale.set(1, 1.05, 1); g.add(body);
  sph(0.8, 0, 2.3, 1.1, 0.92, 1.25, 0.8); for (const k of [-1, 1]) { sph(0.72, k * 0.52, 1.9, -1.75, 0.55, 1, 1.05); g.add(mesh(new THREE.CapsuleGeometry(0.2, 1.7, 6, 12).rotateX(Math.PI / 2), s, k * 0.45, 1.5, 1.75)); }
  sph(0.45, 0, 3.55, 1.45, 0.86, 1.12, 0.92); sph(0.07, 0, 3.5, 1.88, 1, 1.7, 1); // head, nose
  for (const k of [-1, 1]) g.add(Object.assign(mesh(new THREE.SphereGeometry(0.05, 10, 8).scale(1.5, 0.7, 1), mats.dark, k * 0.15, 3.63, 1.83), {}));
  const n = new THREE.Shape(); n.moveTo(-0.42, 1.1); n.quadraticCurveTo(0, 1.42, 0.42, 1.1); n.lineTo(0.98, -0.18); n.lineTo(0.5, -0.3); n.lineTo(0.38, 0.35); n.lineTo(-0.38, 0.35); n.lineTo(-0.5, -0.3); n.lineTo(-0.98, -0.18);
  const nem = document.createElement('canvas'); nem.width = 8; nem.height = 256; const x = nem.getContext('2d'); for (let i = 0; i < 16; i++) { x.fillStyle = i % 2 ? '#2b5a99' : '#e0ab3c'; x.fillRect(0, i * 16, 8, 16); } const nt = new THREE.CanvasTexture(nem); nt.colorSpace = THREE.SRGBColorSpace; nt.wrapS = nt.wrapT = THREE.RepeatWrapping;
  g.add(mesh(new THREE.ExtrudeGeometry(n, { depth: 0.62, bevelEnabled: true, bevelSize: 0.06, bevelThickness: 0.08, bevelSegments: 3 }), dress(new THREE.MeshStandardMaterial({ map: nt, roughness: 0.75 })), 0, 2.85, 0.92));
  g.add(mesh(new THREE.CylinderGeometry(0.07, 0.11, 0.5, 10), mats.blue, 0, 2.93, 1.82)); g.add(mesh(new THREE.ConeGeometry(0.06, 0.34, 8), mats.gold, 0, 4.15, 1.72)); return g;
}
const obMat = carved(1, 256, 2048), wallMat = carved(9, 2048, 2048);
function obelisk(h) { const g = new THREE.Group(), sq = (a, b, hh) => { const c = new THREE.CylinderGeometry(a / Math.SQRT2, b / Math.SQRT2, hh, 4, 1).toNonIndexed(); c.rotateY(Math.PI / 4); c.computeVertexNormals(); const u = c.attributes.uv; for (let i = 0; i < u.count; i++) u.setX(i, (u.getX(i) * 4) % 1.0001); return c; }; g.add(mesh(new THREE.BoxGeometry(3.4, 1.4, 3.4), mats.wall, 0, 0.7, 0)); g.add(mesh(sq(1.35, 2.1, h), obMat, 0, 1.4 + h / 2, 0)); g.add(mesh(sq(0.02, 1.38, 2), mats.gold, 0, h + 2.4, 0)); return g; }
const flags = [];
function gate() {
  const g = new THREE.Group();
  for (const s of [-1, 1]) {
    const b = new THREE.BoxGeometry(17, 25, 6, 1, 1, 1), p = b.attributes.position; for (let i = 0; i < p.count; i++) if (p.getY(i) > 0) { p.setX(i, p.getX(i) * 0.86); p.setZ(i, p.getZ(i) * 0.6); } b.computeVertexNormals();
    g.add(mesh(b, wallMat, s * 13, 12.5, 0)); g.add(mesh(new THREE.BoxGeometry(16, 0.9, 5), mats.stone, s * 13, 25.3, 0));
    for (const k of [8.5, 16.5]) { g.add(mesh(new THREE.CylinderGeometry(0.16, 0.22, 33, 8), mats.dark, s * k, 16.5, 3.9)); const fg = new THREE.PlaneGeometry(5, 1.7, 18, 5).translate(2.5, 0, 0), f = mesh(fg, mats.red, s * k, 31.6, 3.9); f.userData.b = fg.attributes.position.array.slice(); flags.push(f); g.add(f); }
  }
  g.add(mesh(new THREE.BoxGeometry(9.5, 3, 5), wallMat, 0, 15.4, 0)); g.add(mesh(new THREE.BoxGeometry(10.6, 0.8, 5.8), mats.stone, 0, 17.3, 0)); const d = mesh(new THREE.CylinderGeometry(1, 1, 0.3, 32).rotateX(Math.PI / 2), mats.gold, 0, 15.4, 3.0); g.add(d);
  for (const s of [-1, 1]) { const w = new THREE.Shape(); w.moveTo(0, 0.55); w.quadraticCurveTo(1.8, 1.1, 3.4, 0.3); w.lineTo(2.4, -0.2); w.quadraticCurveTo(1.2, -0.3, 0, -0.45); const o = mesh(new THREE.ExtrudeGeometry(w, { depth: 0.12, bevelEnabled: false }), mats.gold, s * 0.95, 15.4, 2.85); o.scale.x = s; o.material = mats.gold.clone(); o.material.side = THREE.DoubleSide; dress(o.material); g.add(o); } return g;
}
// ---------- dust and birds
function dust(n, box, size) { const p = new Float32Array(n * 3).map(() => rnd()); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p.slice(), 3)); const c = document.createElement('canvas'); c.width = c.height = 32; const x = c.getContext('2d'), gr = x.createRadialGradient(16, 16, 0, 16, 16, 16); gr.addColorStop(0, 'rgba(255,225,175,1)'); gr.addColorStop(1, 'rgba(255,200,130,0)'); x.fillStyle = gr; x.fillRect(0, 0, 32, 32);
  const o = new THREE.Points(g, new THREE.PointsMaterial({ map: new THREE.CanvasTexture(c), size, transparent: true, opacity: 0.5, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); o.frustumCulled = false;
  o.userData.tick = (t, at) => { const a = g.attributes.position; for (let i = 0; i < n; i++) { const f = (v) => v - Math.floor(v); a.setXYZ(i, at.x + (f(p[i * 3] + t * 0.018) - 0.5) * box[0], at.y + (f(p[i * 3 + 1] + Math.sin(t * 0.5 + i) * 0.012) - 0.4) * box[1], at.z + (f(p[i * 3 + 2] + t * 0.01) - 0.5) * box[2]); } a.needsUpdate = true; }; return o; }
function birds(n) { const g = new THREE.Group(); for (let i = 0; i < n; i++) { const w = new THREE.BufferGeometry(); w.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0.35, 0, 0, -0.35, 1.5, 0, -0.1, 0, 0, 0.35, 0, 0, -0.35, -1.5, 0, -0.1], 3)); w.computeVertexNormals(); const m = mats.black.clone(); m.side = THREE.DoubleSide; dress(m); const b = new THREE.Mesh(w, m); b.userData.o = V((i % 2 ? 1 : -1) * Math.ceil(i / 2) * 4.2 + rnd(), rnd() * 1.5, Math.ceil(i / 2) * 3.4); g.add(b); }
  g.userData.tick = (t) => g.children.forEach((b, i) => { b.position.copy(b.userData.o); const f = Math.sin(t * 8 + i * 0.9) * 0.55, p = b.geometry.attributes.position; p.setY(2, f); p.setY(5, f); p.needsUpdate = true; }); return g; }

// ---------- shot 1: the Nile
const A = new THREE.Group(); A.add(ground(landA, 0, -330, 900, 900, 260, 260));
const wn = (() => { const s = 256, d = new Uint8Array(s * s * 4), wv = Array.from({ length: 26 }, () => [Math.round((rnd() - 0.5) * 22), Math.round((rnd() - 0.5) * 22), rnd() * 6.28]); for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) { let nx = 0, ny = 0; for (const [a, b, p] of wv) { const c = Math.cos((a * x + b * y) / s * 6.2832 + p) / (4 + Math.hypot(a, b)); nx += a * c; ny += b * c; } const i = (y * s + x) * 4; d[i] = 128 + nx * 13; d[i + 1] = 128 + ny * 13; d[i + 2] = 255; d[i + 3] = 255; } const t = new THREE.DataTexture(d, s, s); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t; })();
const water = new Water(new THREE.PlaneGeometry(1400, 1000), { textureWidth: 720, textureHeight: 1280, waterNormals: wn, sunDirection: V(0, 1, 0), sunColor: 0xffc27a, waterColor: 0x1d3f3a, distortionScale: 2.4, fog: true });
water.material.uniforms.size.value = 5; dress(water.material); water.rotation.x = -Math.PI / 2; water.position.set(0, 0, -420); A.add(water);
const pyrs = (g, y) => { g.add(place(pyramid(232, 148), 62, y, -640, 0.62)); g.add(place(pyramid(214, 140), 330, y, -860, 0.62)); g.add(place(pyramid(110, 68), -95, y, -800, 0.62)); };
pyrs(A, 2);
{ const pl = [], rl = []; for (let i = 0; i < 150; i++) { const z = -30 - rnd() * 470, s = rnd() < 0.55 ? 1 : -1, x = riverX(z) + s * (HALF + 3 + rnd() * 24); pl.push([x, landA(x, z) - 0.2, z, rnd() * 6, 0.75 + rnd() * 0.6]); } pl.push([27.5, landA(27.5, -52), -52, 2.6, 1.15], [-28.5, landA(-28.5, -62), -62, 0.3, 1.2]);
  for (let i = 0; i < 1500; i++) { const z = 20 - rnd() * 330, s = rnd() < 0.5 ? 1 : -1, x = riverX(z) + s * (HALF + rnd() * 4 - 0.6); rl.push([x, landA(x, z) - 0.1, z, 0.6 + rnd() * 0.7]); } A.palms = palms(pl); A.add(A.palms, reeds(rl)); }
const b1 = boat('#8f2f1c'), b2 = boat('#24518f'); A.add(b1, b2); const bird1 = birds(9); A.add(bird1);
// ---------- shot 2: avenue of sphinxes
const B = new THREE.Group(); { const f = (x, z) => dune(x, z) * clamp((Math.abs(x) - 26) / 60) * 1.3; B.add(ground(f, 0, -60, 420, 420, 160, 160)); const road = mesh(new THREE.BoxGeometry(6.6, 0.16, 130), mats.wall, 0, 0.05, -25); B.add(road);
  for (let i = 0; i < 9; i++) for (const s of [-1, 1]) B.add(place(sphinx(), s * 4.9, 0, 4 - i * 7, -s * 0.42)); B.add(place(gate(), 0, 0, -78)); for (const s of [-1, 1]) B.add(place(obelisk(21), s * 5.6, 0, -62)); const l = []; for (let i = 0; i < 26; i++) { const s = i % 2 ? 1 : -1; l.push([s * (9.5 + rnd() * 9), 0, 2 - i * 3.2, rnd() * 6, 0.9 + rnd() * 0.4]); } B.palms = palms(l); B.add(B.palms); }
const walkers = Array.from({ length: 12 }, (_, i) => { const p = person({ robe: i % 3 !== 1, staff: i < 2 || i % 5 === 0, bald: i % 3 === 0 }); p.userData.x = (i % 2 ? 1 : -1) * (0.7 + 0.15 * (i % 3)); p.userData.z = -7 - Math.floor(i / 2) * 2.7; p.rotation.y = Math.PI; B.add(p); return p; });
const fires = []; for (const [x, z] of [[-3.1, -6.5], [3.1, -6.5], [-3.1, -20.5], [3.1, -20.5], [-3.1, -34.5], [3.1, -34.5]]) { const g = new THREE.Group(); g.add(mesh(new THREE.CylinderGeometry(0.1, 0.18, 1.7, 8), mats.dark, 0, 0.85, 0), mesh(new THREE.CylinderGeometry(0.5, 0.25, 0.4, 16), mats.gold, 0, 1.85, 0)); const fl = []; for (let i = 0; i < 9; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(0.2, 10, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(3.2, 1.25, 0.28), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, fog: false })); g.add(m); fl.push(m); } g.position.set(x, 0.1, z); fires.push(fl); B.add(g); }
// ---------- shot 3: the pyramids of Giza
const C = new THREE.Group(); const landC = (x, z) => dune(x * 0.8 + 300, z * 0.8) * 1.15 * clamp((z + 620) / 260) + 10 * Math.exp(-Math.pow((z + 74 + x * 0.12) / 24, 2)); C.add(ground(landC, 0, -380, 1500, 1000, 380, 280));
C.add(place(pyramid(232, 148), 6, 0, -560, 0.62), place(pyramid(214, 138), 250, 0, -800, 0.62), place(pyramid(112, 70), -160, 0, -690, 0.62), place(pyramid(48, 31), -92, 0, -470, 0.62), place(pyramid(44, 28), 108, 0, -430, 0.62));
const line = Array.from({ length: 11 }, (_, i) => { const p = person({ robe: i % 2 === 0, staff: i % 4 === 0 }); C.add(p); return p; }); const bird2 = birds(11); C.add(bird2);
scene.add(A, B, C); const dA = dust(500, [30, 14, 40], 0.05), dB = dust(900, [14, 8, 30], 0.045), dC = dust(700, [40, 20, 60], 0.09); A.add(dA); B.add(dB); C.add(dC);

const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 })); composer.addPass(new RenderPass(scene, cam)); composer.addPass(new UnrealBloomPass(new THREE.Vector2(W / 2, H / 2), 0.34, 0.7, 0.95)); composer.addPass(new OutputPass());
const grade = new ShaderPass({ uniforms: { tDiffuse: { value: null }, t: { value: 0 }, fade: { value: 1 } }, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',
  fragmentShader: `varying vec2 u;uniform sampler2D tDiffuse;uniform float t,fade;float h(vec2 p){p=fract(p*vec2(123.34,456.21)+t);p+=dot(p,p+45.32);return fract(p.x*p.y);}
  void main(){vec3 c=texture2D(tDiffuse,u).rgb;float l=dot(c,vec3(.3,.6,.1));c=mix(vec3(l),c,1.12);c=mix(c*vec3(.93,.99,1.1),c*vec3(1.05,1.,.93),smoothstep(.12,.7,l));c=c*c*(3.-2.*c)*.38+c*.62;vec2 p=u-.5;c*=1.-.62*dot(p,p);c+=(h(u*vec2(1080.,1920.))-.5)*.028;gl_FragColor=vec4(c*fade,1.);}` }); composer.addPass(grade);

let shotNow = -1;
function setShot(n, sun, shadow, at, fog) { A.visible = n === 0; B.visible = n === 1; C.visible = n === 2; U.uSun.value.copy(sun).normalize(); water.material.uniforms.sunDirection.value.copy(U.uSun.value);
  sunL.target.position.copy(at); sunL.position.copy(at).addScaledVector(U.uSun.value, shadow * 3); const c = sunL.shadow.camera; c.left = c.bottom = -shadow; c.right = c.top = shadow; c.near = 1; c.far = shadow * 7; c.updateProjectionMatrix(); scene.fog.density = fog;
  if (shotNow !== n) { shotNow = n; const s = new THREE.Scene(), m = sky.clone(); s.add(m); scene.environment = env.fromScene(s, 0, 1, 9000).texture; scene.environmentIntensity = 0.35; } }
window.CUTS = [0, 3.9, 6.9, 10];
window.renderAt = (t) => {
  U.uT.value = t; water.material.uniforms.time.value = t * 0.55;
  if (t < 3.9) { const k = t / 3.9, e = lerp(k, smooth(k), 0.5); setShot(0, V(-0.80, 0.36, 0.30), 75, V(0, 0, -30), 0.00085);
    cam.fov = 40; cam.position.set(lerp(7, 3.5, e), lerp(2.2, 7.5, e), lerp(52, 18, e)); cam.lookAt(lerp(-2, 12, e), lerp(9, 26, e), -150);
    b1.position.set(lerp(-5.0, -0.2, k), -0.1 + Math.sin(t * 1.3) * 0.06, lerp(-9, -24, k)); b1.rotation.y = 0.55; b1.userData.tick(t); b2.position.set(lerp(17, 12, k), -0.1 + Math.sin(t * 1.1 + 2) * 0.06, lerp(-122, -116, k)); b2.rotation.y = 2.6; b2.userData.tick(t + 3);
    A.palms.userData.sway(t); bird1.position.set(lerp(18, -12, k), lerp(40, 44, k), -130); bird1.rotation.y = 1.3; bird1.scale.setScalar(1.3); bird1.userData.tick(t); dA.userData.tick(t, cam.position); }
  else if (t < 6.9) { const k = (t - 3.9) / 3; setShot(1, V(-0.75, 0.52, 0.12), 46, V(0, 4, -22), 0.0042);
    cam.fov = 46; cam.position.set(lerp(-1.6, 0.6, smooth(k)), lerp(1.5, 3.4, smooth(k)), lerp(13, 1, k)); cam.lookAt(0, lerp(5.2, 7.6, k), -60);
    walkers.forEach((p, i) => { p.position.x = p.userData.x; p.position.z = p.userData.z - (t - 3.9) * 1.15; p.userData.y = 0.13; p.userData.walk(t, i * 1.7); });
    fires.forEach((fl, j) => fl.forEach((m, i) => { const f = (t * 1.7 + i / 9 + j * 0.31) % 1; m.position.set(Math.sin(i * 2.4 + t * 5) * 0.16 * (1 - f), 2 + f * 0.95, Math.cos(i * 1.9 + t * 4) * 0.16 * (1 - f)); m.scale.set(1.25 - f, 1.5 - f, 1.25 - f); m.material.opacity = 0.75 * (1 - f); }));
    flags.forEach((f, j) => { const p = f.geometry.attributes.position, b = f.userData.b; for (let i = 0; i < p.count; i++) { const x = b[i * 3]; p.setZ(i, Math.sin(x * 1.7 - t * 6 + j) * 0.3 * (x / 5)); p.setY(i, b[i * 3 + 1] - x * x * 0.025); } p.needsUpdate = true; f.geometry.computeVertexNormals(); });
    B.palms.userData.sway(t); dB.userData.tick(t, cam.position.clone().add(V(0, 0, -12))); }
  else { const k = (t - 6.9) / 3.1, e = smooth(clamp(k)); setShot(2, V(-0.80, 0.40, 0.42), 330, V(0, 0, -420), 0.00055);
    cam.fov = lerp(44, 40, e); cam.position.set(lerp(-14, 10, e), lerp(10, 48, e), lerp(12, -6, e)); cam.lookAt(lerp(-6, 0, e), lerp(38, 62, e), -560);
    line.forEach((p, i) => { const x = -17 + i * 2.9 + (t - 6.9) * 1.25, z = -74 - x * 0.12; p.position.set(x, 0, z); p.userData.y = landC(x, z) - 0.05; p.rotation.y = Math.PI / 2 + 0.12; p.userData.walk(t, i * 1.3); });
    bird2.position.set(lerp(-38, 46, k), lerp(92, 112, k), -260); bird2.rotation.y = -1.35; bird2.scale.setScalar(2.1); bird2.userData.tick(t); dC.userData.tick(t, cam.position.clone().add(V(0, 0, -30))); }
  cam.updateProjectionMatrix(); cam.updateMatrixWorld(); sky.position.copy(cam.position); U.uSunV.value.copy(U.uSun.value).transformDirection(cam.matrixWorldInverse);
  grade.uniforms.t.value = (t * 7.13) % 1; grade.uniforms.fade.value = clamp((10 - t) / 0.35 + 0.05); composer.render();
};
window.READY = true;
