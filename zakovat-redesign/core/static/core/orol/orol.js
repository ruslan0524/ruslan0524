// Bosh sahifa sahnasi: fotorealistik qatlamlar (osmon, orol, tuman) WebGL shaderlarida jonlanadi. Kutubxona yo'q.
// Tartib: osmon -> sarlavha -> orol -> tuman -> matnlar, shuning uchun sarlavha tom orqasida turadi.
const root = document.documentElement, $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
root.classList.add('js');
const base = new URL('.', import.meta.url).href;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const calm = matchMedia('(prefers-reduced-motion: reduce)');

const NOISE = `
float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float v=0.,a=.5;for(int i=0;i<5;i++){v+=a*noise(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.7;a*=.5;}return v;}`;
const QUAD = `#version 300 es
in vec2 p;out vec2 v;void main(){v=vec2(p.x*.5+.5,.5-p.y*.5);gl_Position=vec4(p,0,1);}`;

const SKY = `#version 300 es
precision highp float;in vec2 v;out vec4 o;uniform sampler2D A,B;uniform vec4 box;uniform vec2 R;uniform float T,K;${NOISE}
vec3 flow(sampler2D s,vec2 u){                                  // bulutlar uzluksiz suriladi: ikki fazali oqim
  float c=smoothstep(.33,.62,u.y),sp=mix(.35,1.,smoothstep(.4,1.,u.y));vec2 d=vec2(-1.,.05)+(vec2(noise(u*5.),noise(u*5.+9.))-.5)*1.1;
  float a=fract(T*.022),b=fract(T*.022+.5);vec2 k=d*c*sp*.034;
  return mix(texture(s,u-k*(a-.5)).rgb,texture(s,u-k*(b-.5)).rgb,abs(a*2.-1.));}
void main(){vec2 u=(v*R-box.xy)/box.zw;vec3 d=flow(A,u),n=flow(B,u);
  vec2 sun=(u-vec2(.018,.328))*vec2(1.78,1.);float g=exp(-dot(sun,sun)*9.);d+=vec3(1.,.72,.38)*g*(.16+.05*sin(T*.5));
  vec2 q=u*vec2(210.,118.),c=floor(q);float h=hash(c);vec2 f=fract(q)-.5-(vec2(hash(c+3.),hash(c+7.))-.5)*.6;
  float star=step(.9,h)*smoothstep(.16*h,.0,length(f))*(.55+.45*sin(T*(1.+h*3.)+h*90.))*smoothstep(.4,.1,u.y);n+=star*vec3(.85,.92,1.);
  o=vec4(mix(d,n,K)+(hash(gl_FragCoord.xy+fract(T))-.5)*.012,1);}`;

const ISLAND = `#version 300 es
precision highp float;in vec2 v;out vec4 o;uniform sampler2D A,B,M;uniform vec4 box;uniform vec2 R;uniform float T,K,F;${NOISE}
void main(){vec2 u=(v*R-box.xy)/box.zw;if(u.x<0.||u.y<0.||u.x>1.||u.y>1.){o=vec4(0);return;}
  float leaf=texture(M,u).g;                                       // shamolda barglar tebranadi
  float gust=.6+.7*noise(vec2(T*.35,u.x*2.));vec2 s=vec2(noise(u*38.+vec2(T*1.5,0.))-.5,noise(u*38.+vec2(4.,T*1.3))-.5)*leaf*.0085*gust;
  s.x+=sin(T*.9+u.y*7.+u.x*4.)*.0011*smoothstep(.52,.95,u.y);     // osilgan ildizlar
  u+=s;vec4 d=texture(A,u),n=texture(B,u);vec3 m=texture(M,u).rgb;float w=m.r;
  float cloud=smoothstep(.36,.66,fbm(vec2(u.x*2.1-T*.045,u.y*1.5+T*.008)));   // orol ustidan bulut soyasi o'tadi
  float side=smoothstep(.75,.0,u.x+u.y*.25);
  d.rgb*=mix(vec3(.80,.83,.92),vec3(1.16,1.13,1.07),cloud);d.rgb+=d.rgb*vec3(.34,.2,.05)*side*cloud;
  d.rgb+=w*vec3(1.,.78,.5)*.10*(.5+.5*sin(T*.7+u.x*30.));
  float fl=.93+.05*noise(vec2(T*2.,floor(u.x*26.)))+.03*sin(T*.6+u.x*12.);n.rgb*=mix(1.,fl,w);
  n.rgb*=mix(.82,1.12,cloud);
  vec4 c=mix(d,n,K);
  float low=smoothstep(.55,1.,u.y)*.5;c.rgb=mix(c.rgb,mix(vec3(.86,.80,.76),vec3(.22,.29,.45),K),low*(.35+.5*fbm(vec2(u.x*3.-T*.05,u.y*3.))));  // pasti havo tumaniga singadi
  c.rgb+=(hash(gl_FragCoord.xy+fract(T))-.5)*.022;o=vec4(c.rgb*c.a,c.a)*F;}`;

const FOG = `#version 300 es
precision highp float;in vec2 v;out vec4 o;uniform vec2 R;uniform float T,K,S,L;${NOISE}
void main(){vec2 p=vec2(v.x*R.x/R.y,v.y)*2.3;float t=T*.05;vec2 w=vec2(fbm(p+t),fbm(p+vec2(5.3,1.7)-t*.7));float d=fbm(p*1.15+w*1.6+vec2(-t*1.8,t*.3));
  float low=smoothstep(.72,1.08,v.y+(d-.5)*.42)*.82*L,side=smoothstep(.34,.0,min(v.x,1.-v.x))*.16*d,wisp=smoothstep(.52,.8,d)*.15*smoothstep(.12,.5,v.y);
  float front=1.02-S*.95,rise=smoothstep(front-.02,front+.26,v.y+(d-.5)*.5),haze=S*(.3+.46*d);
  float a=max(low+side+wisp,max(rise*.97*step(.001,S),haze));
  vec3 c=mix(mix(vec3(.80,.77,.74),vec3(.99,.95,.89),d),mix(vec3(.10,.14,.25),vec3(.36,.43,.60),d),K);
  a=clamp(a,0.,1.);o=vec4(c*a,a);}`;

const BITS_V = `#version 300 es
in vec4 p;uniform float T,K;uniform vec2 R;uniform vec4 box;out float s;out float b;
void main(){float t=T*(.03+p.w*.035)+p.z;float y=fract(t);vec2 leaf=vec2(mix(.02,.98,p.x)+sin(t*21.+p.w*9.)*.03+y*.16,mix(.1,1.25,y));
  vec2 fire=vec2(mix(.05,.95,p.x)+sin(T*.4+p.z*30.)*.03,mix(.22,.44,p.y)+sin(T*.33+p.w*20.)*.03);vec2 u=mix(leaf,fire,step(.5,K));
  vec2 q=(box.xy+u*box.zw)/R;gl_Position=vec4(q.x*2.-1.,1.-q.y*2.,0,1);b=p.w;
  s=K<.5?smoothstep(0.,.08,y)*smoothstep(1.,.8,y):pow(.5+.5*sin(T*(1.+p.w*1.6)+p.z*40.),3.);
  gl_PointSize=box.z*mix(.0062,.0088,step(.5,K))*(.6+p.w*.7);}`;
const BITS_F = `#version 300 es
precision highp float;in float s;in float b;uniform float T,K,F;out vec4 o;
void main(){vec2 c=gl_PointCoord-.5;if(K<.5){float r=T*(1.+b*2.)+b*20.;c=mat2(cos(r),-sin(r),sin(r),cos(r))*c;c.y*=1.6+1.1*sin(r*1.7);float a=smoothstep(.42,.30,length(c)+abs(c.x)*.35)*s;o=vec4(mix(vec3(.80,.42,.10),vec3(.95,.66,.22),b)*a,a)*F;}
  else{float a=(smoothstep(.5,0.,length(c))*.35+smoothstep(.12,.0,length(c)))*s;o=vec4(vec3(1.,.82,.42)*a,a*.4)*F;}}`;

function program(gl, vs, fs) {
  const p = gl.createProgram();
  for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s)); gl.attachShader(p, s);
  }
  gl.linkProgram(p); const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name; u[n] = gl.getUniformLocation(p, n); }
  return { p, u };
}
function layer(id, fs, scale) {
  const canvas = $(id), gl = canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, powerPreference: 'high-performance' });
  if (!gl) throw Error('WebGL2 yo\'q');
  const main = program(gl, QUAD, fs), vao = gl.createVertexArray(), buf = gl.createBuffer();
  gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(main.p, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  const l = { canvas, gl, main, vao, scale, w: 0, h: 0 };
  l.fit = (w, h) => { const r = l.scale(w, h); l.w = w; l.h = h; canvas.width = Math.round(w * r); canvas.height = Math.round(h * r); gl.viewport(0, 0, canvas.width, canvas.height); };
  l.draw = (uniforms) => { gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.useProgram(main.p); gl.bindVertexArray(vao); send(gl, main.u, uniforms); gl.drawArrays(gl.TRIANGLES, 0, 3); };
  return l;
}
const send = (gl, u, values) => { for (const k in values) { const v = values[k], at = u[k]; if (at == null) continue; if (typeof v === 'number') gl.uniform1f(at, v); else gl[`uniform${v.length}f`](at, ...v); } };
async function textures(l, names) {
  const { gl, main } = l; gl.useProgram(main.p);
  await Promise.all(names.map(async ([uniform, file], i) => {
    const img = new Image(); img.src = base + file; await img.decode();
    gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img); gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); for (const s of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, s, uniform === 'M' ? gl.CLAMP_TO_EDGE : gl.MIRRORED_REPEAT);
    gl.useProgram(main.p); gl.uniform1i(main.u[uniform], i);
  }));
}

// --- skroll, fan kartalari, telefon xabarlari (3D bo'lmasa ham ishlaydi)
const tour = $('#fanlar'), parents = $('#ota-onaga'), rooms = $$('.room'), chips = $$('.chips-nav button'), n = rooms.length;
let shown = -1;
const walk = () => Math.max(1, tour.offsetHeight - innerHeight);
function show(i) {
  if (i === shown || !n) return; shown = i;
  rooms.forEach((c, j) => { c.classList.toggle('on', j === i); c.inert = j !== i; }); chips.forEach((c, j) => c.setAttribute('aria-pressed', String(j === i)));
  const bar = chips[i]?.parentElement; bar?.scrollTo({ left: chips[i].offsetLeft - bar.clientWidth / 2 + chips[i].offsetWidth / 2, behavior: calm.matches ? 'instant' : 'smooth' });
}
chips.forEach((b, i) => b.addEventListener('click', () => scrollTo({ top: tour.offsetTop + ((i + 0.5) / n) * walk(), behavior: calm.matches ? 'instant' : 'smooth' })));
const onScroll = () => { show(Math.floor(clamp((scrollY - tour.offsetTop) / walk(), 0, 0.999) * n)); parents.classList.toggle('in', scrollY > parents.offsetTop - innerHeight * 0.45); };
addEventListener('scroll', onScroll, { passive: true }); onScroll();

// --- Tong / Tun (Solar Fog: orol tuman ichiga cho'kadi, eng past nuqtada almashadi)
const SINK = 300, RISE = 1000, buttons = $$('[data-time]'), hour = new Date().getHours();
let night = 0, k = 0, change = null, dirty = true;
const press = () => buttons.forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.time) === night)));
function turn(to, now = performance.now()) { if (to === night) return; night = to; press(); if (calm.matches) { k = to; dirty = true; } else change = { from: k, to, at: now }; }
buttons.forEach((b) => b.addEventListener('click', () => turn(Number(b.dataset.time)))); press();

(async () => {
  const phone = innerWidth < 760, dpr = Math.min(devicePixelRatio || 1, phone ? 2 : 1.75);
  let quality = 1;
  const sky = layer('#osmon', SKY, () => Math.min(1, dpr) * quality), isle = layer('#orol', ISLAND, () => dpr * quality), fog = layer('#tuman', FOG, (w, h) => Math.min(1, 620 / Math.max(w, h)));
  // barglar (tong) va yaltiroq qo'ng'izlar (tun)
  const gl = isle.gl, bits = program(gl, BITS_V, BITS_F), COUNT = 34, vao = gl.createVertexArray(), data = new Float32Array(COUNT * 4).map(() => Math.random());
  gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); const at = gl.getAttribLocation(bits.p, 'p'); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, 4, gl.FLOAT, false, 0, 0);
  await Promise.all([textures(sky, [['A', 'osmon-tong.webp'], ['B', 'osmon-tun.webp']]), textures(isle, [['A', 'orol-tong.webp'], ['B', 'orol-tun.webp'], ['M', 'niqob.webp']])]);

  let W = 0, H = 0, T = 0, last = 0, y = scrollY, slow = 0, seen = 0; const ptr = { x: 0, y: 0, tx: 0, ty: 0 };
  const fit = () => { W = $('#osmon').clientWidth; H = $('#osmon').clientHeight; for (const l of [sky, isle, fog]) l.fit(W, H); dirty = true; };
  fit(); addEventListener('resize', fit); addEventListener('scroll', () => { dirty = true; }, { passive: true });
  addEventListener('pointermove', (e) => { if (e.pointerType !== 'touch') { ptr.tx = e.clientX / innerWidth * 2 - 1; ptr.ty = e.clientY / innerHeight * 2 - 1; } }, { passive: true });
  for (const l of [sky, isle, fog]) l.canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); root.classList.remove('is-live'); });

  // orolning ekrandagi o'rni: markaz nuqtasi (u, v) ekranning (x, y) joyida, kengligi w
  const spots = () => { const tall = W < H * 0.95, vh = innerHeight; return tall
    ? [{ u: 0.5, v: 0, x: W * 0.5, y: vh * 0.375, w: W * 1.06 }, { u: 0.468, v: 0.17, x: W * 0.5, y: vh * 0.27, w: W * 3.1 }, { u: 0.5, v: 0.3, x: W * 0.5, y: vh * 0.34, w: W * 1.7 }]
    : [{ u: 0.5, v: 0, x: W * 0.5, y: vh * 0.355, w: Math.min(W * 0.66, vh * 1.1) }, { u: 0.525, v: 0.18, x: W * 0.66, y: vh * 0.47, w: W * 1.42 }, { u: 0.5, v: 0.32, x: W * 0.4, y: vh * 0.5, w: W * 0.72 }]; };

  function frame(now) {
    requestAnimationFrame(frame); if (document.hidden) { last = 0; return; }
    const still = calm.matches; if (still && !dirty) return; dirty = false;
    const ms = last ? now - last : 16, dt = Math.min(ms / 1000, 0.05); last = now; T = still ? 12 : T + dt;
    if (!still && ++seen > 40 && ms < 250) { slow = ms > 24 ? slow + 1 : Math.max(0, slow - 0.5); if (slow > 30 && quality > 0.5) { quality *= 0.8; slow = seen = 0; fit(); } }   // sekin telefonda aniqlik biroz pasayadi
    y = still ? scrollY : mix(y, scrollY, 1 - Math.exp(-dt * 7)); const e = still ? 1 : 1 - Math.exp(-dt * 4); ptr.x += (ptr.tx - ptr.x) * e; ptr.y += (ptr.ty - ptr.y) * e;
    if (y > parents.offsetTop + parents.offsetHeight + 60) return;                     // sahna oddiy sahifa ostida qoldi

    const zoom = smooth(0.08, 1, y / tour.offsetTop), end = tour.offsetTop + walk(), back = smooth(end + innerHeight * 0.1, parents.offsetTop, y), drift = clamp((y - tour.offsetTop) / walk());
    let sink = 0, surge = 0, swap = k;
    if (change) {
      const d = now - change.at;
      if (d < SINK) { const x = d / SINK; sink = x * x * (3 - 2 * x) * 0.27; } else { sink = Math.pow(1 - clamp((d - SINK) / RISE), 3.4) * 0.27; k = mix(change.from, change.to, smooth(SINK * 0.6, SINK + 420, d)); }
      swap = d >= SINK ? change.to : change.from; surge = smooth(0, SINK * 0.92, d) * (1 - smooth(SINK + 90, SINK + RISE * 0.92, d)); if (d > SINK + RISE) { k = change.to; change = null; }
    }
    const dusk = Math.max(k, back), K = Math.max(swap, back); root.style.setProperty('--z', zoom.toFixed(3)); root.style.setProperty('--k', (zoom < 0.5 ? k : dusk).toFixed(3));   // ota-onalar bo'limida o'zi kechga aylanadi

    const [A, B, C] = spots(), place = (a, b, t) => ({ u: mix(a.u, b.u, t), v: mix(a.v, b.v, t), x: mix(a.x, b.x, t), y: mix(a.y, b.y, t), w: a.w * Math.pow(b.w / a.w, t) });
    let P = place(A, B, zoom); if (back > 0) P = place(P, C, back); P.w *= 1 + drift * 0.05 * (1 - back);
    const h = P.w * 572 / 818, box = [P.x - P.u * P.w - ptr.x * P.w * 0.012, P.y - P.v * h + sink * H + Math.sin(T * 0.55) * H * 0.006 * (1 - zoom) - ptr.y * h * 0.008, P.w, h];
    const cover = Math.max(W / 1280, H / 720) * (1.08 + zoom * 0.34 - back * 0.2), sw = 1280 * cover, sh = 720 * cover, sbox = [(W - sw) * 0.5 - ptr.x * 7, (H - sh) * (0.4 + zoom * 0.12) - ptr.y * 5, sw, sh];
    const cloudPass = Math.sin(clamp((zoom - 0.12) / 0.76) * Math.PI) * 0.42 + Math.sin(back * Math.PI) * 0.4;
    sky.draw({ box: sbox, R: [W, H], T, K: dusk }); isle.draw({ box, R: [W, H], T, K, F: 1 });
    gl.useProgram(bits.p); gl.bindVertexArray(vao); send(gl, bits.u, { box, R: [W, H], T, K, F: 1 - surge }); if (!still) gl.drawArrays(gl.POINTS, 0, COUNT);
    fog.draw({ R: [W, H], T, K: dusk, S: Math.max(surge, cloudPass), L: mix(1, 0.55, zoom) });
    if (!root.classList.contains('is-live')) { root.classList.add('is-live'); if (hour < 6 || hour >= 18) setTimeout(() => turn(1), still ? 0 : 1400); }   // kechqurun kirganlarga tun tushadi
  }
  requestAnimationFrame(frame);
})().catch((error) => { console.warn('Jonli sahna o\'chirildi:', error); root.classList.add('no-live'); });
