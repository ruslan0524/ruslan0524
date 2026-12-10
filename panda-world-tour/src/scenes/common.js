/* Sahna ichidagi umumiy elementlar: yer, o'simlik, osmon, yulduzlar */
(function (PW) {
  const f = PW.f;
  PW.sky = (L, id, stops) => `<defs>${PW.grad(id, stops)}</defs><rect width="${L.W}" height="${L.H}" fill="url(#${id})"/>`;
  PW.ground = (L, c1, c2) => `<defs>${PW.grad('gr' + c1.slice(1), [[0, c1], [1, c2]])}</defs>` +
    `<rect x="0" y="${L.gy - 30}" width="${L.W}" height="${L.H - L.gy + 30}" fill="url(#gr${c1.slice(1)})"/>`;
  PW.hills = (L, y, amp, color, seed, op = 1) => {
    const r = PW.rng(seed); let d = `M0,${L.H} L0,${f(y)}`;
    const n = 7;
    for (let i = 1; i <= n; i++) d += ` Q${f((i - 0.5) / n * L.W)},${f(y - amp * (0.4 + r()))} ${f(i / n * L.W)},${f(y + (r() - 0.5) * amp * 0.5)}`;
    return `<path d="${d} L${L.W},${L.H}Z" fill="${color}" opacity="${op}"/>`;
  };
  PW.drift = (t, speed, span, off = 0) => ((t * speed + off) % span + span) % span;
  PW.clouds = (L, t, n, y0, y1, fill, op, seed) => {
    const r = PW.rng(seed); let s = '';
    for (let i = 0; i < n; i++) {
      const sp = 10 + r() * 14, sz = 0.7 + r() * 1.1, y = PW.lerp(y0, y1, r());
      const x = PW.drift(t, sp, L.W + 500, r() * (L.W + 500)) - 250;
      s += PW.cloud(x, y, sz, fill, op);
    }
    return s;
  };
  PW.stars = (L, t, n, ymax, seed) => {
    const r = PW.rng(seed); let s = '';
    for (let i = 0; i < n; i++) {
      const x = r() * L.W, y = r() * ymax, rad = 1.6 + r() * 3.2, ph = r() * 6.28;
      const tw = 0.45 + 0.55 * Math.sin(t * (1.5 + r() * 2) + ph);
      s += `<circle cx="${f(x)}" cy="${f(y)}" r="${f(rad)}" fill="#fff8d8" opacity="${f(0.35 + 0.65 * Math.max(0, tw))}"/>`;
    }
    return s;
  };
})(window.PW);
