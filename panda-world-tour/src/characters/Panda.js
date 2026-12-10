/* Panda: qayta ishlatiladigan SVG rig. PW.panda(o) -> SVG matni.
   Koordinatalar: (0,0) = oyoq ostidagi yer; tepaga qarab manfiy y. Balandligi ~ 450 birlik.
   Parametrlar (o):
     x,y,s,flip   joylashuv, o'lcham, ko'zgu
     t            soniya (ko'z qisish, nafas, qo'l qimirlashi uchun)
     walk         0..1 yurish/sakrash kuchi
     mouth        'smile' | 'o' | 'talk' | 'chew'
     brow         -1..1 (qoshlar: -1 g'amgin, 0 oddiy, 1 ko'tarilgan)
     look {x,y}   ko'z qorachig'i siljishi (-1..1)
     armR, armL   qo'l burchagi (daraja, 0 = pastga, 90 = yon tomonga, 180 = yuqoriga)
     wave         0..1 (o'ng qo'l ko'tarilib silkitiladi)
     hat          null | {y, rot}  (y = 0 boshda; manfiy = tepada)
     glasses      0..1 (ko'zoynak tushishi)
     bamboo       0..1 (ryukzakdan chiqib turgan bambuk)
     item         null | {kind, side:'R'|'L', pop}
     camLift, flash   kamera ko'tarilishi va chaqnash
*/
(function (PW) {
  const OUT = PW.OUT, f = PW.f;
  const FUR = '#fffdf7', BLACK = '#23202b';

  function arm(side, ang, t) {
    const sx = side === 'R' ? 92 : -92, sy = -198, L = 84;
    const a = ang * Math.PI / 180;
    const ex = sx + (side === 'R' ? 1 : -1) * Math.sin(a) * L;
    const ey = sy + Math.cos(a) * L;
    return { sx, sy, ex, ey, svg:
      `<line x1="${f(sx)}" y1="${f(sy)}" x2="${f(ex)}" y2="${f(ey)}" stroke="${BLACK}" stroke-width="58" stroke-linecap="round"/>` +
      `<circle cx="${f(ex)}" cy="${f(ey)}" r="11" fill="#5a4a5e" opacity=".55"/>` };
  }

  function item(kind, x, y, t, pop) {
    const sc = pop == null ? 1 : PW.easeBack(PW.clamp(pop));
    let g = '';
    if (kind === 'bamboo') {
      g = `<g transform="rotate(-18)"><rect x="-9" y="-120" width="18" height="140" rx="8" fill="#7ac74f" stroke="${OUT}" stroke-width="5"/>` +
          [-80, -40, 0].map((yy) => `<line x1="-10" y1="${yy}" x2="10" y2="${yy}" stroke="${OUT}" stroke-width="4"/>`).join('') +
          `<path d="M9,-100 q34,-6 44,-34 q-30,2 -44,18z" fill="#5fae4b" stroke="${OUT}" stroke-width="4"/></g>`;
    } else if (kind === 'croissant') {
      g = `<g transform="translate(0,-26) rotate(-12)"><path d="M-58,10 Q-62,-30 -22,-38 Q0,-48 22,-38 Q62,-30 58,10 Q40,-8 28,6 Q14,-12 0,4 Q-14,-12 -28,6 Q-40,-8 -58,10Z" fill="#e4a64c" stroke="${OUT}" stroke-width="5" stroke-linejoin="round"/>` +
          `<path d="M-30,-30 q4,16 -2,32 M0,-40 q6,20 0,42 M30,-30 q-4,16 2,32" stroke="#b9772a" stroke-width="4" fill="none" stroke-linecap="round"/></g>`;
    } else if (kind === 'bread') {
      const steam = [0, 1, 2].map((i) => { const ph = (t * 1.2 + i * 0.33) % 1; return `<path d="M${-22 + i * 22},${-44 - ph * 50} q10,-14 0,-26 q-10,-12 0,-24" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round" opacity="${f(0.8 * (1 - ph))}"/>`; }).join('');
      g = `<g transform="translate(0,-30)"><ellipse cx="0" cy="0" rx="70" ry="52" fill="#e9b565" stroke="${OUT}" stroke-width="6"/>` +
          `<ellipse cx="0" cy="0" rx="38" ry="26" fill="#d99a42" stroke="#b9772a" stroke-width="3"/>` +
          Array.from({ length: 12 }, (_, i) => { const a = i / 12 * Math.PI * 2; return `<circle cx="${f(Math.cos(a) * 52)}" cy="${f(Math.sin(a) * 37)}" r="3.4" fill="#b9772a"/>`; }).join('') +
          `<path d="M-26,-4 Q0,-16 26,-4 M-22,6 Q0,-2 22,6" stroke="#b9772a" stroke-width="3" fill="none"/>${steam}</g>`;
    }
    return `<g transform="translate(${f(x)} ${f(y)}) scale(${f(sc)})">${g}</g>`;
  }

  PW.panda = function (o) {
    const t = o.t || 0, walk = o.walk || 0;
    const phase = t * 9;
    const bounceY = Math.abs(Math.sin(phase)) * 22 * walk + Math.sin(t * 2.6) * 3 * (1 - walk);
    const squash = 1 + Math.sin(t * 2.6 + 1) * 0.012 * (1 - walk);
    const blinkT = (t + (o.seed || 0)) % 3.1;
    const blink = blinkT < 0.13 ? 0.08 : 1;
    const look = o.look || { x: 0, y: 0 };
    const amaze = o.mouth === 'o' ? 1 : 0;
    const eyeR = 14 + amaze * 4;

    // qo'llar
    let angR = o.armR != null ? o.armR : 16 + Math.sin(phase) * 18 * walk;
    let angL = o.armL != null ? o.armL : 16 - Math.sin(phase) * 18 * walk;
    if (o.wave) angR = PW.lerp(angR, 148 + Math.sin(t * 11) * 22, PW.ease(o.wave));
    const aR = arm('R', angR, t), aL = arm('L', angL, t);

    // oyoqlar
    const legL = Math.sin(phase) * 9 * walk, legR = -legL;
    let s = `<ellipse cx="0" cy="2" rx="150" ry="17" fill="rgba(30,20,40,.2)"/>`;
    s += `<g transform="translate(0 ${f(-bounceY)}) translate(0 0) scale(1 ${f(squash)})">`;

    // ryukzak (orqada)
    s += `<rect x="-128" y="-262" width="256" height="176" rx="40" fill="#ec8a2b" stroke="${OUT}" stroke-width="8"/>` +
         `<rect x="-128" y="-262" width="256" height="58" rx="30" fill="#f5a14a" stroke="${OUT}" stroke-width="8"/>` +
         `<rect x="-62" y="-150" width="124" height="52" rx="14" fill="#d9731a" stroke="${OUT}" stroke-width="6"/>` +
         `<rect x="-132" y="-286" width="130" height="34" rx="17" fill="#3d86a6" stroke="${OUT}" stroke-width="7"/>`;
    if (o.bamboo > 0) {
      const h = 120 * PW.easeOut(o.bamboo);
      s += `<g transform="translate(86 -262)"><rect x="-10" y="${f(-h)}" width="20" height="${f(h + 14)}" rx="9" fill="#7ac74f" stroke="${OUT}" stroke-width="5"/>` +
           `<line x1="-10" y1="${f(-h * 0.55)}" x2="10" y2="${f(-h * 0.55)}" stroke="${OUT}" stroke-width="4"/>` +
           `<path d="M10,${f(-h + 22)} q30,-4 40,-32 q-30,4 -40,20z" fill="#5fae4b" stroke="${OUT}" stroke-width="4"/></g>`;
    }
    // oyoqlar
    s += `<ellipse cx="-58" cy="${f(-34 + legL)}" rx="46" ry="38" fill="${BLACK}"/><ellipse cx="58" cy="${f(-34 + legR)}" rx="46" ry="38" fill="${BLACK}"/>`;
    s += `<ellipse cx="-58" cy="${f(-26 + legL)}" rx="22" ry="14" fill="#5a4a5e" opacity=".5"/><ellipse cx="58" cy="${f(-26 + legR)}" rx="22" ry="14" fill="#5a4a5e" opacity=".5"/>`;
    // tana
    s += `<ellipse cx="0" cy="-150" rx="108" ry="116" fill="${FUR}" stroke="${OUT}" stroke-width="8"/>`;
    // tasmalar
    s += `<path d="M-72,-232 Q-84,-160 -64,-96 M72,-232 Q84,-160 64,-96" stroke="${OUT}" stroke-width="26" fill="none" stroke-linecap="round"/>` +
         `<path d="M-72,-232 Q-84,-160 -64,-96 M72,-232 Q84,-160 64,-96" stroke="#d9731a" stroke-width="15" fill="none" stroke-linecap="round"/>` +
         `<path d="M-72,-176 L72,-176" stroke="${OUT}" stroke-width="16" stroke-linecap="round"/><path d="M-72,-176 L72,-176" stroke="#d9731a" stroke-width="8" stroke-linecap="round"/>`;
    // bo'yindagi kamera
    const cl = (o.camLift || 0) * 70;
    s += `<path d="M-62,-236 Q0,-96 62,-236" stroke="${OUT}" stroke-width="7" fill="none"/>` +
         `<g transform="translate(0 ${f(-112 - cl)}) scale(${f(1 + (o.camLift || 0) * 0.35)})">` +
         `<rect x="-36" y="-24" width="72" height="48" rx="10" fill="#34363f" stroke="${OUT}" stroke-width="6"/>` +
         `<rect x="-14" y="-33" width="28" height="12" rx="4" fill="#34363f" stroke="${OUT}" stroke-width="5"/>` +
         `<circle cx="0" cy="2" r="17" fill="#cfd5e0" stroke="${OUT}" stroke-width="5"/><circle cx="0" cy="2" r="11" fill="#6aa9d6"/><circle cx="-4" cy="-2" r="4" fill="#fff" opacity=".9"/>` +
         `<circle cx="26" cy="-12" r="4" fill="#ff6b5c"/>`;
    if (o.flash > 0) {
      const fr = o.flash;
      s += `<g opacity="${f(fr)}"><circle cx="0" cy="2" r="${f(40 + 60 * (1 - fr))}" fill="#fff"/>` +
           Array.from({ length: 8 }, (_, i) => { const a = i * Math.PI / 4; return `<line x1="${f(Math.cos(a) * 30)}" y1="${f(2 + Math.sin(a) * 30)}" x2="${f(Math.cos(a) * (80 + 50 * (1 - fr)))}" y2="${f(2 + Math.sin(a) * (80 + 50 * (1 - fr)))}" stroke="#fff6b8" stroke-width="9" stroke-linecap="round"/>`; }).join('') + `</g>`;
    }
    s += `</g>`;

    // bosh
    s += `<circle cx="-94" cy="-392" r="40" fill="${BLACK}"/><circle cx="94" cy="-392" r="40" fill="${BLACK}"/>` +
         `<circle cx="-94" cy="-392" r="19" fill="#ffb3c4" opacity=".55"/><circle cx="94" cy="-392" r="19" fill="#ffb3c4" opacity=".55"/>`;
    s += `<ellipse cx="0" cy="-304" rx="132" ry="108" fill="${FUR}" stroke="${OUT}" stroke-width="8"/>`;
    // ko'z dog'lari
    s += `<ellipse cx="-52" cy="-298" rx="31" ry="42" transform="rotate(24 -52 -298)" fill="${BLACK}"/><ellipse cx="52" cy="-298" rx="31" ry="42" transform="rotate(-24 52 -298)" fill="${BLACK}"/>`;
    // ko'zlar
    for (const sg of [-1, 1]) {
      const ex = sg * 49 + look.x * 5, ey = -302 + look.y * 5;
      s += `<g transform="translate(${f(sg * 49)} -302) scale(1 ${blink}) translate(${f(-sg * 49)} 302)">` +
           `<circle cx="${f(sg * 49)}" cy="-302" r="${eyeR}" fill="#fff"/>` +
           `<circle cx="${f(ex + look.x * 3)}" cy="${f(ey + look.y * 3)}" r="${f(eyeR * 0.58)}" fill="#14111a"/>` +
           `<circle cx="${f(ex + look.x * 3 - 3)}" cy="${f(ey + look.y * 3 - 4)}" r="3.6" fill="#fff"/></g>`;
    }
    // ko'zoynak
    if (o.glasses > 0) {
      const gy = -302 - (1 - PW.ease(o.glasses)) * 90;
      s += `<g transform="translate(0 ${f(gy + 302)})" opacity="${f(PW.clamp(o.glasses * 3))}">` +
           `<rect x="-86" y="-326" width="72" height="50" rx="20" fill="#111018" stroke="#fff" stroke-width="3"/>` +
           `<rect x="14" y="-326" width="72" height="50" rx="20" fill="#111018" stroke="#fff" stroke-width="3"/>` +
           `<line x1="-14" y1="-308" x2="14" y2="-308" stroke="#111018" stroke-width="7"/>` +
           `<path d="M-72,-312 l22,-0 M-66,-300 l14,0 M28,-312 l22,0 M34,-300 l14,0" stroke="#fff" stroke-width="4" opacity=".55" stroke-linecap="round"/></g>`;
    }
    // qoshlar
    const br = o.brow || 0;
    s += `<g stroke="${BLACK}" stroke-width="8" stroke-linecap="round" fill="none">` +
         `<path d="M-76,${f(-354 - br * 16 + (br < 0 ? -br * 6 : 0))} Q-52,${f(-366 - br * 20)} -28,${f(-354 - br * 12 + (br < 0 ? br * 8 : 0))}"/>` +
         `<path d="M76,${f(-354 - br * 16 + (br < 0 ? -br * 6 : 0))} Q52,${f(-366 - br * 20)} 28,${f(-354 - br * 12 + (br < 0 ? br * 8 : 0))}"/></g>`;
    // burun, yonoq, og'iz
    s += `<ellipse cx="0" cy="-272" rx="17" ry="11" fill="${BLACK}"/><ellipse cx="-4" cy="-275" rx="5" ry="2.6" fill="#fff" opacity=".6"/>`;
    s += `<circle cx="-92" cy="-262" r="17" fill="#ff9fb0" opacity=".55"/><circle cx="92" cy="-262" r="17" fill="#ff9fb0" opacity=".55"/>`;
    const m = o.mouth || 'smile';
    if (m === 'o') {
      s += `<ellipse cx="0" cy="-244" rx="15" ry="20" fill="#3b1620" stroke="${BLACK}" stroke-width="5"/><ellipse cx="0" cy="-236" rx="8" ry="7" fill="#ff7b95"/>`;
    } else if (m === 'talk' || m === 'chew') {
      const k = m === 'talk' ? (Math.sin(t * 15) * 0.5 + 0.5) : (Math.sin(t * 8) * 0.5 + 0.5) * 0.7;
      const ry = 4 + k * 15;
      s += `<path d="M0,-262 L0,-256" stroke="${BLACK}" stroke-width="5" stroke-linecap="round"/>` +
           `<ellipse cx="0" cy="${f(-250 + ry * 0.2)}" rx="${f(20 - k * 3)}" ry="${f(ry)}" fill="#3b1620" stroke="${BLACK}" stroke-width="5"/>` +
           `<ellipse cx="0" cy="${f(-250 + ry * 0.75)}" rx="${f(11 - k * 2)}" ry="${f(Math.max(2, ry * 0.45))}" fill="#ff7b95"/>`;
    } else {
      s += `<path d="M0,-266 L0,-258 M-28,-258 Q-14,-238 0,-258 Q14,-238 28,-258" stroke="${BLACK}" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
    }
    // shlyapa
    if (o.hat) {
      s += `<g transform="translate(0 ${f(o.hat.y)}) rotate(${f(o.hat.rot || 0)} 0 -392)">` +
           `<ellipse cx="0" cy="-386" rx="156" ry="32" fill="#c8964a" stroke="${OUT}" stroke-width="8"/>` +
           `<path d="M-96,-390 Q-100,-494 0,-496 Q100,-494 96,-390 Q0,-364 -96,-390Z" fill="#dcae62" stroke="${OUT}" stroke-width="8" stroke-linejoin="round"/>` +
           `<path d="M-96,-404 Q0,-376 96,-404 L96,-390 Q0,-364 -96,-390Z" fill="#7b4a24" stroke="${OUT}" stroke-width="5"/>` +
           `<path d="M0,-456 l8,16 18,3 -13,12 3,18 -16,-9 -16,9 3,-18 -13,-12 18,-3z" fill="#fff3b0" stroke="${OUT}" stroke-width="3"/></g>`;
    }
    // qo'llar (bosh ustidan)
    s += aL.svg + aR.svg;
    // buyumlar
    if (o.item) {
      const a = o.item.side === 'L' ? aL : aR;
      s += item(o.item.kind, a.ex, a.ey, t, o.item.pop);
    }
    s += `</g>`;
    return `<g transform="translate(${f(o.x)} ${f(o.y)}) scale(${f((o.flip ? -1 : 1) * o.s)} ${f(o.s)})">${s}</g>`;
  };
})(window.PW);
