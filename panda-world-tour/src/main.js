/* renderFrame(t): butun kadr t (soniya) bo'yicha sof funksiya sifatida chiziladi */
(function (PW) {
  const f = PW.f;
  const q = new URLSearchParams(location.search);
  const FMT = q.get('fmt') === '9x16' ? '9x16' : '16x9';
  const L = PW.layout(FMT);
  const TOTAL = 45;
  const CAPS = [
    'Bugun Pandoʻsh katta sayohatga chiqmoqda! 🌍🐼',
    'Birinchi bekat — Parij! Eyfel oldida selfi! 📸🥐',
    'Misr piramidalari... bu yer juda issiq ekan! ☀️🐪',
    'Yaponiya bahori va mazali ramen! 🌸🍜',
    'Va eng goʻzal manzil — Samarqand! Keyingi bekat qayer boʻlsin? 💬✨',
  ];

  document.documentElement.style.setProperty('--W', L.W + 'px');
  document.documentElement.style.setProperty('--H', L.H + 'px');
  document.body.className = FMT === '9x16' ? 'portrait' : 'landscape';
  const svg = document.getElementById('stage');
  svg.setAttribute('viewBox', `0 0 ${L.W} ${L.H}`);
  svg.setAttribute('width', L.W); svg.setAttribute('height', L.H);
  const capEl = document.getElementById('cap');
  Object.assign(capEl.style, { left: L.cap.left + 'px', top: L.cap.top + 'px', width: L.cap.width + 'px', fontSize: L.cap.size + 'px' });
  const layer = document.getElementById('layer');

  // sarlavhalar: so'zlarni bir marta yaratamiz (joylashuv barqaror bo'lishi uchun)
  const capWords = CAPS.map((txt, i) => {
    const box = document.createElement('div'); box.className = 'line'; box.hidden = true;
    const ws = txt.split(' ').map((w) => { const s = document.createElement('span'); s.textContent = w; box.appendChild(s); box.appendChild(document.createTextNode(' ')); return s; });
    capEl.appendChild(box); return { box, ws };
  });

  function wipe(t) {
    let g = '';
    for (const b of [8, 17, 26, 35]) {
      const p = PW.seg(t, b - 0.75, b + 0.75);
      if (p <= 0 || p >= 1) continue;
      const w = L.W, e = w - 2.6 * w * PW.ease(p), span = 1.6 * w;
      // bulutlar massasi
      g += `<rect x="${f(e + 50)}" y="-20" width="${f(span - 100)}" height="${L.H + 40}" fill="#fff"/>`;
      const r = PW.rng(b);
      for (let i = 0; i < 9; i++) { const y = (i / 8) * (L.H + 80) - 40, rr = 90 + r() * 70; g += `<circle cx="${f(e + 50 + (r() * 30))}" cy="${f(y)}" r="${f(rr)}" fill="#fff"/><circle cx="${f(e + span - 50 - r() * 30)}" cy="${f(y + 20)}" r="${f(rr)}" fill="#fff"/>`; }
      g += `<g opacity=".9">${PW.cloud(e + 220, L.H * 0.3, 1.8, '#eaf6ff', 1)}${PW.cloud(e + 560, L.H * 0.72, 2.2, '#eaf6ff', 1)}</g>`;
      // samolyot (chapga uchadi, yetakchi chekka yonida)
      const px = e - 60 - (1 - p) * 40, py = L.H * 0.5 + Math.sin(p * 9) * 18;
      const sc = L.portrait ? 1.7 : 1.4;
      g += `<g transform="translate(${f(px)} ${f(py)}) scale(${-sc} ${sc}) rotate(-6)" stroke="${PW.OUT}" stroke-width="5" stroke-linejoin="round">` +
        `<path d="M-70,-14 L-30,-14 L-60,-58 L-34,-58 L20,-14 L84,-14 Q108,-12 108,0 Q108,12 84,12 L20,12 L-34,50 L-60,50 L-30,12 L-70,12 Q-82,0 -70,-14Z" fill="#ff6a5e"/>` +
        `<rect x="40" y="-9" width="14" height="10" rx="3" fill="#bfe6f4" stroke-width="3"/><rect x="62" y="-9" width="14" height="10" rx="3" fill="#bfe6f4" stroke-width="3"/><rect x="84" y="-9" width="10" height="10" rx="3" fill="#bfe6f4" stroke-width="3"/></g>`;
      // iz
      g += `<path d="M${f(px + 110)},${f(py)} H${f(px + 700)}" stroke="#fff" stroke-width="14" stroke-linecap="round" opacity=".7" stroke-dasharray="40 26"/>`;
    }
    return g;
  }

  function captions(t) {
    CAPS.forEach((_, i) => {
      const ts = PW.sceneTimes[i], te = PW.sceneTimes[i + 1];
      const { box, ws } = capWords[i];
      const vis = t >= ts + 0.45 && t <= te - 0.2;
      box.hidden = !vis;
      if (!vis) return;
      const t0 = ts + 0.55, dur = i === 4 ? 3.4 : 2.6, n = ws.length;
      const out = 1 - PW.seg(t, te - 0.6, te - 0.2);
      box.style.opacity = f(out);
      ws.forEach((s, k) => {
        const p = PW.seg(t, t0 + (k / n) * dur, t0 + (k / n) * dur + 0.32);
        const b = PW.easeBack(p);
        s.style.opacity = f(PW.clamp(p * 2));
        s.style.transform = `translateY(${f((1 - b) * 26)}px) scale(${f(0.6 + 0.4 * b)})`;
      });
    });
  }

  window.renderFrame = function (t) {
    t = PW.clamp(t, 0, TOTAL - 0.001);
    let i = 0; while (i < 4 && t >= PW.sceneTimes[i + 1]) i++;
    const lt = t - PW.sceneTimes[i];
    let s = PW.scenes[i](lt, L, t);
    s += wipe(t);
    const fade = 1 - PW.seg(t, 0, 0.8);
    if (fade > 0) s += `<rect width="${L.W}" height="${L.H}" fill="#fff" opacity="${f(fade)}"/>`;
    layer.innerHTML = s;
    captions(t);
  };
  window.__fmt = FMT; window.__size = [L.W, L.H];
  const go = () => { window.renderFrame(0); window.ready = true; };
  (document.fonts && document.fonts.load ? Promise.all([document.fonts.load('600 40px Geist'), document.fonts.load('600 40px Geist', 'ʻ')]).then(() => document.fonts.ready) : Promise.resolve()).then(go, go);
})(window.PW);
