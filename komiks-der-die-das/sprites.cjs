// All captions of the Reel as transparent PNGs: node sprites.cjs <out folder>
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path'); const out = process.argv[2], D = __dirname + '/pack/';
const uri = (f, t) => `data:${t};base64,${fs.readFileSync(D + 'assets/' + f).toString('base64')}`;
const ff = (n, w, f) => `@font-face{font-family:${n};font-weight:${w};src:url(${uri(f, 'font/woff2')})}`;
const st = `${ff('Comic', 700, 'comic-neue-latin-700-normal.woff2')}${ff('Outfit', 700, 'outfit-latin-700-normal.woff2')}${ff('Outfit', 800, 'outfit-latin-800-normal.woff2')}
*{box-sizing:border-box;margin:0}body{background:transparent;font:700 76px/1.14 Comic;color:#15112a}#x{display:inline-block;padding:30px;white-space:nowrap}
.cap{background:#fff7e4;border:6px solid #15112a;border-radius:10px;padding:22px 34px 24px;box-shadow:10px 10px 0 rgba(21,17,42,.75);-webkit-text-stroke:1.6px currentColor}b{color:#6d3df0}
.bub{position:relative;background:#fff;border:6px solid #15112a;border-radius:44px;padding:26px 44px 28px;text-align:center;-webkit-text-stroke:1.6px currentColor}.bub svg{position:absolute;overflow:visible;top:-94px}.o{font-family:Outfit;color:#fff;text-align:center;line-height:1.1}`;
const tail = (x, m) => `<svg style="left:${x}px" width="90" height="100"><path d="M8 101 L${m} 6 L84 101" fill="#fff" stroke="#15112a" stroke-width="6" stroke-linejoin="round"/></svg>`;
const five = (a, b, v) => `<div class="cap" style="font-size:72px;${v ? 'background:#6d3df0;color:#fff' : ''}"><b>${a}</b>${b}</div>`;
const S = {
  cap1: `<div class=cap><b>00:40.</b> Ertaga<br>A1 imtihoni...</div>`,
  bub2: `<div style="padding-top:94px"><div class=bub style="font-size:58px">${tail(440, 52)}Yana adashdim...<br>Qaysi biri <span style="color:#b45a00">der</span>, qaysi biri <span style="color:#6d3df0">das</span>?!</div></div>`,
  cap3: `<div class=cap>Lekin endi<br><b>yolg‘iz emas...</b></div>`,
  cap4: `<div class=cap style="font-size:64px">O‘zi gapiradigan <b>AI Ustoz</b></div>`,
  bub4: `<div style="padding-top:94px"><div class=bub style="font-size:66px">${tail(290, 52)}«<span style="color:#d3264d">Ihnen</span> emas — <span style="color:#0b7a4b">dir</span>.<br>Qoida oddiy...»</div></div>`,
  f1: five('12 ta', ' Lektion'), f2: five('4 ta', ' real imtihon'), f2alt: five('4 ta', ' imtihon testi'), f3: five('', 'AI Ustoz', 1),
  mark: `<img src="${uri('logo_mark.png', 'image/png')}" style="width:280px;display:block">`, word: `<img src="${uri('logo_word.png', 'image/png')}" style="width:480px;display:block">`,
  h1: `<div class=o style="font-weight:800;font-size:104px;letter-spacing:-1px">Birinchi 4 ta dars —</div>`, h2: `<div class=o style="font-weight:800;font-size:178px;letter-spacing:2px;color:#ffc23d">BEPUL</div>`,
  pill: `<div class=o style="background:#6d3df0;border:4px solid #cdb8ff;border-radius:99px;padding:24px 48px 26px;font-weight:700;font-size:50px">Profil havolasidan boshlang →</div>`,
  bot: `<div class=o style="font-weight:700;font-size:48px;color:#e6dcff">Telegram: @lernify_ai</div>`,
};
(async () => { const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1200, height: 700 } });
  for (const [n, h] of Object.entries(S)) { await p.setContent(`<!doctype html><meta charset=utf-8><style>${st}</style><div id=x>${h}</div>`); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(80); await p.locator('#x').screenshot({ path: path.join(out, n + '.png'), omitBackground: true }); }
  await b.close(); })();
