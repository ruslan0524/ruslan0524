// Yoy bo'ylab aylanadigan kartalar (surish, inersiya) va video kelguncha turadigan fan animatsiyalari.
const root = document.documentElement, $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const W = 360, H = 600, TAU = Math.PI * 2;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), ease = (v) => { v = clamp(v); return v * v * (3 - 2 * v); };

// --- fan animatsiyalari: g — 2D kontekst (360x600), t — soniya
const pen = (g, color, width) => { g.strokeStyle = color; g.lineWidth = width; g.lineCap = g.lineJoin = 'round'; };
const text = (g, s, x, y, font, color, align = 'center') => { g.font = font; g.fillStyle = color; g.textAlign = align; g.fillText(s, x, y); };
const INTER = '"Inter Tight", sans-serif', HAND = 'Caveat, cursive';
function trace(g, points, k) { // siniq chiziqni k (0..1) gacha chizadi
  const L = points.slice(1).map((p, i) => Math.hypot(p[0] - points[i][0], p[1] - points[i][1])); let left = L.reduce((a, b) => a + b, 0) * k;
  g.beginPath(); g.moveTo(...points[0]); for (let i = 0; i < L.length && left > 0; i++) { const f = Math.min(1, left / L[i]); g.lineTo(points[i][0] + (points[i + 1][0] - points[i][0]) * f, points[i][1] + (points[i + 1][1] - points[i][1]) * f); left -= L[i]; } g.stroke();
}
const ART = {
  math(g, t) {
    const c = t % 9, out = 1 - ease((c - 8.2) / 0.7); g.globalAlpha = out;
    g.strokeStyle = 'rgba(255,255,255,.12)'; g.lineWidth = 1.5; for (let i = 0; i <= 12; i++) { g.beginPath(); g.moveTo(i * 30, 0); g.lineTo(i * 30, H); g.stroke(); } for (let i = 0; i <= 20; i++) { g.beginPath(); g.moveTo(0, i * 30); g.lineTo(W, i * 30); g.stroke(); }
    const A = [120, 300], B = [240, 300], C = [120, 210];
    pen(g, '#fff', 6); trace(g, [C, A, B, C], ease(c / 1.6));
    const sq = (pts, k, color) => { if (k <= 0) return; g.fillStyle = color; g.globalAlpha = out * 0.85 * ease((k - 0.6) / 0.4); g.beginPath(); pts.forEach((p, i) => (i ? g.lineTo(...p) : g.moveTo(...p))); g.fill(); g.globalAlpha = out; pen(g, '#fff', 4); trace(g, [...pts, pts[0]], ease(k)); };
    sq([[120, 210], [30, 210], [30, 300], [120, 300]], (c - 1.6) / 1, '#ffd45c'); sq([[120, 300], [120, 420], [240, 420], [240, 300]], (c - 2.4) / 1, '#ff8a6b'); sq([[120, 210], [210, 90], [330, 180], [240, 300]], (c - 3.2) / 1.2, '#8fd3ff');
    const s = 'a² + b² = c²'; text(g, s.slice(0, Math.floor(clamp((c - 4.4) / 1.4) * s.length)), 180, 482, `700 46px ${INTER}`, '#fff');
  },
  uzbek(g, t) {
    const c = t % 7, words = [['Kitob —', 0], ['bilim', 1.5], ['bulog\'i', 2.8]]; g.globalAlpha = 1 - ease((c - 6.3) / 0.6);
    pen(g, 'rgba(17,19,31,.16)', 2); for (let i = 0; i < 6; i++) { g.beginPath(); g.moveTo(30, 190 + i * 62); g.lineTo(330, 190 + i * 62); g.stroke(); }
    let tip = null; words.forEach(([w, at], i) => { const k = clamp((c - at) / 1.2); if (k <= 0) return; g.font = `700 104px ${HAND}`; const wide = g.measureText(w).width, y = 185 + i * 124; g.save(); g.beginPath(); g.rect(0, y - 110, 40 + wide * k, 160); g.clip(); text(g, w, 40, y, g.font, '#11131f', 'left'); g.restore(); if (k < 1 || i === 2) tip = [44 + wide * k, y - 18 + Math.sin(c * 26) * 12 * (k < 1)]; });
    if (tip) { g.save(); g.translate(...tip); g.rotate(-0.7); g.fillStyle = '#2340c8'; g.beginPath(); g.roundRect(26, -13, 130, 26, 7); g.fill(); g.fillStyle = '#ffe9b8'; g.beginPath(); g.moveTo(0, 0); g.lineTo(27, -13); g.lineTo(27, 13); g.fill(); g.fillStyle = '#11131f'; g.beginPath(); g.moveTo(0, 0); g.lineTo(9, -4.4); g.lineTo(9, 4.4); g.fill(); g.restore(); }
  },
  english(g, t) {
    const c = t % 8, box = (x, y, w, k, fill, color, s, right) => { if (k <= 0) return; const e = 1 + 2.2 * Math.pow(clamp(k) - 1, 3) + 1.2 * Math.pow(clamp(k) - 1, 2); g.save(); g.translate(right ? x + w : x, y + 80); g.scale(e, e); g.translate(right ? -w : 0, -80); g.fillStyle = fill; g.beginPath(); g.roundRect(0, 0, w, 80, right ? [28, 28, 6, 28] : [28, 28, 28, 6]); g.fill(); text(g, s, w / 2, 53, `700 38px ${INTER}`, color); g.restore(); };
    g.globalAlpha = 1 - ease((c - 7.3) / 0.6); box(26, 96, 190, c / 0.5, '#fff', '#e8503a', 'Hello!'); box(120, 204, 214, (c - 1.3) / 0.5, '#ffd45c', '#11131f', 'How are', true);
    if (c > 2.4 && c < 3.5) { g.fillStyle = 'rgba(255,255,255,.9)'; g.beginPath(); g.roundRect(26, 312, 130, 80, [28, 28, 28, 6]); g.fill(); for (let i = 0; i < 3; i++) { g.fillStyle = '#e8503a'; g.beginPath(); g.arc(64 + i * 28, 352 - Math.max(0, Math.sin(c * 9 - i)) * 9, 8, 0, TAU); g.fill(); } }
    box(26, 312, 250, (c - 3.5) / 0.5, '#fff', '#e8503a', 'I am fine'); box(150, 420, 184, (c - 4.8) / 0.5, '#ffd45c', '#11131f', 'Great!', true);
  },
  german(g, t) {
    const L = [['der', 'Tisch', '#6fa8ff'], ['die', 'Schule', '#ff7d6b'], ['das', 'Buch', '#ffd45c']], step = t / 2.2, i = Math.floor(step), f = ease((step - i - 0.62) / 0.38);
    for (let d = 3; d >= 0; d--) { const [a, n, color] = L[(i + d) % 3], q = d - f; g.save(); g.translate(180, 270 + q * 26); if (d === 0) { g.translate(-f * 420, -f * 40); g.rotate(-f * 0.5); } const s = 1 - Math.max(0, q) * 0.09; g.scale(s, s); g.globalAlpha = d === 3 ? f : 1; g.fillStyle = color; g.beginPath(); g.roundRect(-130, -165, 260, 330, 30); g.fill(); text(g, a, 0, -22, `800 112px ${INTER}`, '#1b1d33'); text(g, n, 0, 68, `600 52px ${INTER}`, '#1b1d33'); g.restore(); }
  },
  chemistry(g, t) {
    const y = 330; g.save(); g.beginPath(); const flask = () => { g.moveTo(148, 110); g.lineTo(148, 240); g.lineTo(62, 430); g.quadraticCurveTo(50, 466, 90, 468); g.lineTo(270, 468); g.quadraticCurveTo(310, 466, 298, 430); g.lineTo(212, 240); g.lineTo(212, 110); }; flask(); g.clip();
    for (const [k, color] of [[0, '#ffd45c'], [1.4, '#ff8a4c']]) { g.fillStyle = color; g.beginPath(); g.moveTo(0, H); for (let x = 0; x <= W; x += 10) g.lineTo(x, y + k * 16 + Math.sin(x * 0.032 + t * (2.2 - k * 0.5) + k) * 9); g.lineTo(W, H); g.fill(); } g.restore();
    for (let i = 0; i < 16; i++) { const q = (t * (0.16 + (i % 5) * 0.035) + i * 0.137) % 1, h = 455 - q * 420, inside = h > 240, x = 180 + Math.sin(i * 2.4) * (inside ? 70 * clamp((h - 200) / 200, 0.2) : 18) + Math.sin(t * 2 + i) * (inside ? 4 : 14); g.fillStyle = h > y ? 'rgba(255,255,255,.75)' : `rgba(255,212,92,${0.95 * (1 - q * 0.7)})`; g.beginPath(); g.arc(x, h, 5 + (i % 4) * 3 + q * 5, 0, TAU); g.fill(); }
    pen(g, '#fff', 8); g.beginPath(); flask(); g.stroke(); g.beginPath(); g.moveTo(132, 108); g.lineTo(228, 108); g.stroke();
  },
  physics(g, t) {
    const c = Math.cos(t * 3.1), L = 250, r = 23; pen(g, '#11131f', 10); g.beginPath(); g.moveTo(60, 112); g.lineTo(300, 112); g.stroke();
    for (let i = 0; i < 5; i++) { const a = i === 0 ? Math.min(0, c) * 0.3 : i === 4 ? Math.max(0, c) * 0.3 : 0, x0 = 180 + (i - 2) * r * 2, x = x0 + Math.sin(a) * L, y = 116 + Math.cos(a) * L; pen(g, 'rgba(17,19,31,.6)', 3); g.beginPath(); g.moveTo(x0, 116); g.lineTo(x, y); g.stroke(); g.fillStyle = i === 0 || i === 4 ? '#2340c8' : '#11131f'; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); g.fillStyle = 'rgba(255,255,255,.55)'; g.beginPath(); g.arc(x - 7, y - 8, 6, 0, TAU); g.fill(); }
    text(g, 'E = mv²/2', 180, 480, `700 46px ${INTER}`, '#11131f');
  },
  biology(g, t) {
    const dots = []; for (let i = 0; i < 17; i++) { const a = i * 0.46 + t * 1.3, y = 62 + i * 27; const x1 = 180 + Math.cos(a) * 92, x2 = 180 - Math.cos(a) * 92; pen(g, 'rgba(255,255,255,.4)', 5); g.beginPath(); g.moveTo(x1, y); g.lineTo(x2, y); g.stroke(); dots.push([Math.sin(a), x1, y, '#ffd45c'], [-Math.sin(a), x2, y, '#ff9ecb']); }
    dots.sort((a, b) => a[0] - b[0]).forEach(([z, x, y, color]) => { g.globalAlpha = 0.6 + (z + 1) * 0.2; g.fillStyle = color; g.beginPath(); g.arc(x, y, 13 + z * 5, 0, TAU); g.fill(); });
  },
  star(g, t) { for (let k = 3; k >= 0; k--) { g.save(); g.translate(180, 270); g.rotate(t * 0.25 * (k % 2 ? 1 : -1) + k); g.fillStyle = ['#ffd45c', '#fff', '#8fb2ff', 'rgba(255,255,255,.2)'][k]; g.beginPath(); for (let i = 0; i < 10; i++) { const a = (i * Math.PI) / 5, r = (60 + k * 42) * (i % 2 ? 0.5 : 1); g.lineTo(Math.cos(a) * r, Math.sin(a) * r); } g.fill(); g.restore(); } },
};
const DARK = new Set(['uzbek', 'physics']); // och fondagi kartada yozuv to'q bo'ladi

// --- karusel
const row = $('.reels'), originals = $$('.reel');
if (row && originals.length) {
  const count = Math.max(2, Math.ceil(11 / originals.length)), cards = [];
  for (let k = 0; k < count; k++) for (const el of originals) { const c = k ? row.appendChild(el.cloneNode(true)) : el; if (k) { c.tabIndex = -1; c.setAttribute('aria-hidden', 'true'); } cards.push({ el: c, art: c.dataset.art, copy: k > 0 }); }
  const sources = {};
  for (const card of cards) {
    const { el } = card; if (DARK.has(card.art) && !el.dataset.video) el.querySelector('b').style.color = '#11131f';
    if (el.dataset.video) { const v = Object.assign(document.createElement('video'), { muted: true, loop: true, playsInline: true, preload: 'none', src: el.dataset.video }); if (el.dataset.poster) v.poster = el.dataset.poster; el.prepend(v); el.append(document.createElement('i')); card.video = v; }
    else { const c = document.createElement('canvas'); c.width = W; c.height = H; el.prepend(c); card.g = c.getContext('2d'); card.canvas = c; }
  }
  root.classList.add('live');

  const PITCH = 196, total = cards.length * PITCH; let ru = 1, vw = 0, shift = 0, speed = 0, last = 0, drag = null, moved = 0, seen = true, tick = 0, clock = 0;
  const fit = () => { vw = row.clientWidth; ru = vw < 861 ? vw / 470 : Math.max(Math.min(vw / 1440, innerHeight / 1000), vw / 1900); row.style.setProperty('--ru', `${ru}px`); lay(); };
  // aylana ichki devoridagidek: chetga borgan sari karta balandroq, tashqi qirrasi ichkisidan uzun
  const corner = (p, a, b, r) => { const n = (q) => { const d = Math.hypot(q[0] - p[0], q[1] - p[1]); return [p[0] + ((q[0] - p[0]) * r) / d, p[1] + ((q[1] - p[1]) * r) / d].map((v) => v.toFixed(1)); }; return [n(a), p.map((v) => v.toFixed(1)), n(b)]; };
  function lay() {
    const half = Math.max(vw / 2 / ru, 1) * (vw < 861 ? 1.05 : 0.98), edge = (x) => 280 + 92 * Math.pow(Math.min(1.5, Math.abs(x) / half), 2.6);
    cards.forEach((card, i) => {
      let t = ((((i * PITCH - shift) % total) + total) % total); if (t > total / 2) t -= total;
      const x = t * (1 + 0.083 * Math.pow(t / half, 2)), d = Math.min(1.4, Math.abs(x) / half), w = 170 + 48 * d * d, on = Math.abs(x) - w / 2 < half * 1.06; card.on = on;
      card.el.style.opacity = on ? '' : '0'; card.el.style.pointerEvents = on ? '' : 'none'; if (!on) return; // yashirin emas: klaviatura bilan yetib borsa bo'ladi
      const hl = edge(x - w / 2), hr = edge(x + w / 2), h = Math.max(hl, hr), P = [[0, (h - hl) / 2], [w, (h - hr) / 2], [w, (h + hr) / 2], [0, (h + hl) / 2]].map((p) => p.map((v) => v * ru));
      const path = P.map((p, k) => { const [a, m, b] = corner(p, P[(k + 3) % 4], P[(k + 1) % 4], 15 * ru); return `${k ? 'L' : 'M'}${a}Q${m} ${b}`; }).join('') + 'Z';
      card.el.style.setProperty('--b', `${(((h - (hl + (hr - hl) * 0.25)) / 2 + Math.abs(hl - hr) * 0.12) * ru).toFixed(1)}px`);
      Object.assign(card.el.style, { width: `${w * ru}px`, height: `${h * ru}px`, clipPath: `path("${path}")`, transform: `translate(${(vw / 2 + (x - w / 2) * ru).toFixed(1)}px, ${((196 - h / 2) * ru).toFixed(1)}px)` });
    });
  }
  function paint(t) {
    const done = {};
    for (const card of cards) {
      if (!card.on || !card.g) continue; const g = card.g; g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.clearRect(0, 0, W, H);
      if (done[card.art]) g.drawImage(done[card.art], 0, 0); else { g.save(); (ART[card.art] ?? ART.star)(g, t); g.restore(); done[card.art] = card.canvas; }
    }
  }
  const play = () => cards.forEach((c) => { if (!c.video || calm) return; if (c.on && seen && !document.hidden) { if (c.video.paused) c.video.play().catch(() => {}); } else if (!c.video.paused) c.video.pause(); });
  function frame(now) {
    requestAnimationFrame(frame); if (!seen || document.hidden) { last = 0; return; }
    const dt = last ? Math.min((now - last) / 1000, 0.05) : 0; last = now; clock += dt;
    if (!drag) { shift += (calm ? 0 : 44) * dt * (row.matches(':hover') || row.contains(document.activeElement) ? 0.15 : 1) + speed * dt; speed *= Math.pow(0.05, dt); if (Math.abs(speed) < 1) speed = 0; }
    if (!calm || drag || speed) lay();
    if (++tick % 2 && !calm) paint(clock); if (tick % 20 === 1) play();
  }
  row.addEventListener('pointerdown', (e) => { if (e.button) return; drag = { x: e.clientX, at: performance.now(), id: e.pointerId }; moved = 0; speed = 0; });
  addEventListener('pointermove', (e) => {
    if (!drag || e.pointerId !== drag.id) return; const dx = e.clientX - drag.x, now = performance.now(); if (!dx) return; moved += Math.abs(dx); shift -= dx / ru;
    speed = speed * 0.6 + (-dx / ru / Math.max(1, now - drag.at)) * 1000 * 0.4; drag.x = e.clientX; drag.at = now; if (moved > 6) row.classList.add('drag'); if (calm) lay();
  });
  const drop = () => { if (!drag) return; if (performance.now() - drag.at > 90) speed = 0; speed = clamp(speed, -2600, 2600); drag = null; row.classList.remove('drag'); };
  addEventListener('pointerup', drop); addEventListener('pointercancel', drop); row.addEventListener('dragstart', (e) => e.preventDefault());
  // bosilganda: videosi bo'lsa ovozi bilan ochiladi, bo'lmasa shu fanning narxi va vaqtiga olib boradi
  const kino = $('#kino'), big = kino.querySelector('video');
  row.addEventListener('click', (e) => {
    const el = e.target.closest('.reel'); if (!el) return; e.preventDefault(); if (moved > 6) return;
    if (el.dataset.video) { big.src = el.dataset.video; kino.querySelector('b').textContent = el.querySelector('b').textContent; const a = kino.querySelector('a'); if (el.dataset.course) a.dataset.course = el.dataset.course; else delete a.dataset.course; kino.showModal(); big.play().catch(() => {}); }
    else { const target = $(`#fan-${el.dataset.course}`); target?.scrollIntoView({ block: 'center', behavior: calm ? 'instant' : 'smooth' }); target?.animate([{ background: '#ffe9ae' }, { background: '#ffe9ae', offset: 0.6 }, { background: 'transparent' }], 2200); }
  });
  const shut = () => { kino.close(); }; kino.addEventListener('close', () => { big.pause(); big.removeAttribute('src'); }); kino.querySelector('.close').addEventListener('click', shut); kino.querySelector('a').addEventListener('click', shut); kino.addEventListener('click', (e) => { if (e.target === kino) shut(); });
  row.addEventListener('focusin', (e) => { const i = cards.findIndex((c) => c.el === e.target); if (i >= 0 && e.target.matches(':focus-visible')) { let d = (((i * PITCH - shift) % total) + total) % total; if (d > total / 2) d -= total; shift += d; row.scrollLeft = 0; lay(); } });

  new IntersectionObserver(([e]) => { seen = e.isIntersecting; play(); }, { rootMargin: '80px' }).observe(row);
  document.addEventListener('visibilitychange', play); addEventListener('resize', fit); shift = PITCH * 0; fit();
  Promise.all(['700 46px "Inter Tight"', '700 104px Caveat'].map((f) => document.fonts.load(f))).finally(() => { clock = calm ? 5.6 : 0; paint(5.6); requestAnimationFrame(frame); });

  if (!calm) { // bir martalik kirish
    const go = (el, from, delay, ms = 700) => el?.animate([{ opacity: 0, ...from }, { opacity: 1, transform: 'none', filter: 'none' }], { duration: ms, delay, easing: 'cubic-bezier(.2,.75,.2,1)', fill: 'backwards' });
    go($('.badge'), { transform: 'scale(.8)' }, 60, 500); $$('h1 span').forEach((el, i) => go(el, { transform: 'translateY(34px)', filter: 'blur(12px)' }, 120 + i * 110, 800)); go($('.lead'), { transform: 'translateY(16px)' }, 380); go(row, { transform: 'translateY(60px)' }, 420, 900); go($('.ring'), { transform: 'scale(.85)' }, 700, 500);
    $$('.hero svg path').forEach((p) => { const l = p.getTotalLength(); p.animate([{ strokeDasharray: l, strokeDashoffset: l }, { strokeDasharray: l, strokeDashoffset: 0 }], { duration: 800, delay: 1000, easing: 'ease-out', fill: 'backwards' }); }); $$('.note').forEach((el) => el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 400, delay: 900, fill: 'backwards' }));
  }
}

const parents = $('#ota-onaga'); root.classList.add('js');
if (parents) new IntersectionObserver(([e], o) => { if (e.isIntersecting) { parents.classList.add('in'); o.disconnect(); } }, { threshold: 0.35 }).observe(parents);
