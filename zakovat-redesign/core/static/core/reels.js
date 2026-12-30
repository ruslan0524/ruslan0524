// Yoy bo'ylab aylanadigan kartalar (surish, inersiya): har birida qisqa video.
const root = document.documentElement, $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));

// --- karusel
const row = $('.reels'), originals = $$('.reel');
if (row && originals.length) {
  const count = Math.max(2, Math.ceil(11 / originals.length)), cards = [];
  for (let k = 0; k < count; k++) for (const el of originals) { const c = k ? row.appendChild(el.cloneNode(true)) : el; if (k) { c.tabIndex = -1; c.setAttribute('aria-hidden', 'true'); } cards.push({ el: c }); }
  for (const card of cards) {
    const { el } = card, face = document.createElement('span'); face.className = 'face'; face.append(...el.childNodes); el.append(face); card.up = 0;
    el.addEventListener('pointerenter', (e) => { card.hot = e.pointerType !== 'touch'; }); el.addEventListener('pointerleave', () => { card.hot = false; });
    if (!el.dataset.video) continue;
    const v = Object.assign(document.createElement('video'), { muted: true, loop: true, playsInline: true, preload: 'none' }); v.setAttribute('muted', ''); v.setAttribute('playsinline', '');
    v.addEventListener('playing', () => v.classList.add('on'), { once: true }); face.querySelector('img')?.after(v) ?? face.prepend(v); card.video = v;
    if ('own' in el.dataset) face.append(document.createElement('i'));
  }
  root.classList.add('live');

  const PITCH = 196, total = cards.length * PITCH; let ru = 1, vw = 0, shift = 0, speed = 0, last = 0, drag = null, moved = 0, seen = true, tick = 0, pace = 40;
  const fit = () => { vw = row.clientWidth; ru = vw < 861 ? vw / 470 : Math.max(Math.min(vw / 1440, innerHeight / 1000), vw / 1900); row.style.setProperty('--ru', `${ru}px`); row.style.perspective = `${VIEW * ru}px`; lay(); };
  // haqiqiy 3D: kartalar silindrning ichki devorida turadi, faqat transform o'zgaradi (GPU, silliq)
  const Q = devicePixelRatio >= 2 ? 1.2 : 1.8; row.style.setProperty('--q', Q); // oddiy ekranda karta kattaroq chizilib kichraytiriladi: burilganda ham tiniq
  const R = 1000, VIEW = 1000, tilt = { x: 0, y: 0, tx: 0, ty: 0 };
  function lay(dt = 1) {
    const near = vw < 861 ? 0.62 : 1, r = R * near, reach = Math.min(1.25, (vw / 2 / ru + 330) / r), e = 1 - Math.exp(-dt * 9);
    cards.forEach((card, i) => {
      let t = ((((i * PITCH - shift) % total) + total) % total); if (t > total / 2) t -= total;
      const a = t / r, on = Math.abs(a) < reach; if (on !== card.on) { card.on = on; card.el.style.opacity = on ? '' : '0'; card.el.style.pointerEvents = on ? '' : 'none'; } // yashirin emas: klaviatura bilan yetib borsa bo'ladi
      card.show = Math.abs(Math.sin(a) * r) * ru < vw / 2 + 90 * ru; // ekranda ko'rinib turibdi: faqat shular o'ynaydi
      if (!on) return;
      card.up += ((card.hot && !drag ? 1 : 0) - card.up) * e;
      const x = Math.sin(a) * r, z = (1 - Math.cos(a)) * r + card.up * 46, y = -card.up * 8;
      card.el.style.transform = `translate(-50%, -50%) translate3d(${(x * ru).toFixed(2)}px, ${(y * ru).toFixed(2)}px, ${(z * ru).toFixed(2)}px) rotateY(${(-a * 57.2958 + tilt.x * 3 * card.up).toFixed(3)}deg) rotateX(${(-tilt.y * 5 * card.up).toFixed(3)}deg) scale(${1 / Q})`;
      card.el.style.zIndex = String(Math.round(z));
    });
  }
  const play = () => cards.forEach((c) => { if (!c.video || calm) return; if (c.show && seen && !document.hidden) { if (!c.video.src) c.video.src = c.el.dataset.video; if (c.video.paused) c.video.play().catch(() => {}); } else if (!c.video.paused) c.video.pause(); });
  function frame(now) {
    requestAnimationFrame(frame); if (!seen || document.hidden) { last = 0; return; }
    const dt = last ? Math.min((now - last) / 1000, 0.05) : 0; last = now;
    if (!drag) { shift += (calm ? 0 : pace) * dt + speed * dt; speed *= Math.pow(0.05, dt); if (Math.abs(speed) < 1) speed = 0; }
    const m = 1 - Math.exp(-dt * 6); tilt.x += (tilt.tx - tilt.x) * m; tilt.y += (tilt.ty - tilt.y) * m; pace += (40 * (cards.some((c) => c.hot) || row.contains(document.activeElement) ? 0.12 : 1) - pace) * m;
    if (!calm || drag || speed) lay(dt);
    tick++; if (tick % 20 === 1) play();
  }
  addEventListener('pointermove', (e) => { if (e.pointerType === 'touch') return; tilt.tx = e.clientX / innerWidth * 2 - 1; tilt.ty = e.clientY / innerHeight * 2 - 1; }, { passive: true });
  row.addEventListener('pointerdown', (e) => { if (e.button) return; drag = { x: e.clientX, at: performance.now(), id: e.pointerId }; moved = 0; speed = 0; });
  addEventListener('pointermove', (e) => {
    if (!drag || e.pointerId !== drag.id) return; const dx = e.clientX - drag.x, now = performance.now(); if (!dx) return; moved += Math.abs(dx); shift -= dx / ru;
    speed = speed * 0.6 + (-dx / ru / Math.max(1, now - drag.at)) * 1000 * 0.4; drag.x = e.clientX; drag.at = now; if (moved > 6) row.classList.add('drag'); if (calm) lay();
  });
  const drop = () => { if (!drag) return; if (performance.now() - drag.at > 90) speed = 0; speed = clamp(speed, -2600, 2600); drag = null; row.classList.remove('drag'); };
  addEventListener('pointerup', drop); addEventListener('pointercancel', drop); row.addEventListener('dragstart', (e) => e.preventDefault());
  // bosilganda: markazning o'z videosi ovozi bilan ochiladi, tasviriy bo'lsa shu fanning narxi va vaqtiga olib boradi
  const kino = $('#kino'), big = kino.querySelector('video');
  row.addEventListener('click', (e) => {
    const el = e.target.closest('.reel'); if (!el) return; e.preventDefault(); if (moved > 6) return;
    if ('own' in el.dataset && el.dataset.video) { big.src = el.dataset.video; kino.querySelector('b').textContent = el.querySelector('b').textContent; const a = kino.querySelector('a'); if (el.dataset.course) a.dataset.course = el.dataset.course; else delete a.dataset.course; kino.showModal(); big.play().catch(() => {}); }
    else { const target = $(`#fan-${el.dataset.course}`); target?.scrollIntoView({ block: 'center', behavior: calm ? 'instant' : 'smooth' }); target?.animate([{ background: '#e3e8f4' }, { background: '#e3e8f4', offset: 0.6 }, { background: 'transparent' }], 2200); }
  });
  const shut = () => { kino.close(); }; kino.addEventListener('close', () => { big.pause(); big.removeAttribute('src'); }); kino.querySelector('.close').addEventListener('click', shut); kino.querySelector('a').addEventListener('click', shut); kino.addEventListener('click', (e) => { if (e.target === kino) shut(); });
  row.addEventListener('focusin', (e) => { const i = cards.findIndex((c) => c.el === e.target); if (i >= 0 && e.target.matches(':focus-visible')) { let d = (((i * PITCH - shift) % total) + total) % total; if (d > total / 2) d -= total; shift += d; row.scrollLeft = 0; lay(); } });

  new IntersectionObserver(([e]) => { seen = e.isIntersecting; play(); }, { rootMargin: '80px' }).observe(row);
  document.addEventListener('visibilitychange', play); addEventListener('resize', fit); shift = PITCH * 0; fit();
  play(); requestAnimationFrame(frame);

  if (!calm) { // bir martalik kirish
    const go = (el, from, delay, ms = 700) => el?.animate([{ opacity: 0, ...from }, { opacity: 1, transform: 'none', filter: 'none' }], { duration: ms, delay, easing: 'cubic-bezier(.2,.75,.2,1)', fill: 'backwards' });
    go($('.badge'), { transform: 'scale(.8)' }, 60, 500); $$('h1 span').forEach((el, i) => go(el, { transform: 'translateY(34px)', filter: 'blur(12px)' }, 120 + i * 110, 800)); go($('.lead'), { transform: 'translateY(16px)' }, 380); go(row, { transform: 'translateY(60px)' }, 420, 900); go($('.ring'), { transform: 'scale(.85)' }, 700, 500);
    $$('.hero svg path').forEach((p) => { const l = p.getTotalLength(); p.animate([{ strokeDasharray: l, strokeDashoffset: l }, { strokeDasharray: l, strokeDashoffset: 0 }], { duration: 800, delay: 1000, easing: 'ease-out', fill: 'backwards' }); }); $$('.note').forEach((el) => el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 400, delay: 900, fill: 'backwards' }));
  }
}

const parents = $('#ota-onaga'); root.classList.add('js');
if (parents) new IntersectionObserver(([e], o) => { if (e.isIntersecting) { parents.classList.add('in'); o.disconnect(); } }, { threshold: 0.35 }).observe(parents);
