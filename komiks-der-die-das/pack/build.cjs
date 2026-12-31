// Six finished frames: node build.cjs [@telegram_handle]   -> output/frame1.png … frame6.png (1080x1920)
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const D = __dirname, handle = process.argv[2] || '';
const uri = (f, t) => `data:${t};base64,${fs.readFileSync(path.join(D, f)).toString('base64')}`;
const font = (n, w, f) => `@font-face{font-family:${n};font-weight:${w};src:url(${uri('assets/' + f, 'font/woff2')})}`;
const css = `${font('Comic', 700, 'comic-neue-latin-700-normal.woff2')}${font('Outfit', 700, 'outfit-latin-700-normal.woff2')}${font('Outfit', 800, 'outfit-latin-800-normal.woff2')}
:root{--ink:#15112a;--paper:#fff7e4;--violet:#6d3df0;--gold:#ffc23d}
*{box-sizing:border-box;margin:0}body{width:1080px;height:1920px;overflow:hidden;position:relative;background:#15112a;font:700 64px/1.14 Comic;color:var(--ink)}
.bg{position:absolute;inset:0;width:1080px;height:1920px}
.cap{position:absolute;background:var(--paper);border:6px solid var(--ink);border-radius:10px;padding:22px 34px 24px;box-shadow:10px 10px 0 rgba(21,17,42,.75)}
.cap,.bub{-webkit-text-stroke:1.6px currentColor}.cap b{color:var(--violet)}
.bub{position:absolute;background:#fff;border:6px solid var(--ink);border-radius:44px;padding:24px 40px 26px;text-align:center}
.bub svg{position:absolute;overflow:visible}
.no{color:#d3264d}.ok{color:#0b7a4b}`;
const tail = (style, d) => `<svg style="${style}" width="90" height="100"><path d="${d}" fill="#fff" stroke="#15112a" stroke-width="6" stroke-linejoin="round"/></svg>`;
const frames = {
  frame1: ['input/frame1.jpg', `<div class="cap" style="left:70px;top:270px;font-size:76px"><b>00:40.</b> Ertaga<br>A1 imtihoni...</div>`],
  frame2: ['input/frame2.jpg', `<div class="bub" style="left:80px;right:80px;padding:26px 20px 28px;top:1400px;font-size:58px">${tail('left:470px;top:-94px', 'M8 101 L52 8 L84 101')}Yana adashdim...<br>Qaysi biri <span style="color:#b45a00">der</span>, qaysi biri <span style="color:#6d3df0">das</span>?!</div>`],
  frame3: ['input/frame3.jpg', `<div class="cap" style="left:70px;top:270px;font-size:76px">Lekin endi<br><b>yolg‘iz emas...</b></div>`],
  frame4: ['assets/frame4_phone.png', `<div class="cap" style="left:410px;top:262px;font-size:62px;text-align:center">O‘zi gapiradigan<br><b>AI Ustoz</b></div>
    <div class="bub" style="left:200px;width:680px;top:1398px;font-size:56px">${tail('left:285px;top:-94px', 'M8 101 L58 4 L84 101')}«<span class="no">Ihnen</span> emas — <span class="ok">dir</span>.<br>Qoida oddiy...»</div>`],
  frame5: ['input/frame5.jpg', FIVE('4 ta real imtihon')],
  frame6: ['input/frame6.jpg', `<style>.c{position:absolute;left:0;right:0;text-align:center;font-family:Outfit;color:#fff}</style>
    <div class="c" style="top:330px;height:420px;background:radial-gradient(closest-side,rgba(190,150,255,.55),rgba(150,110,255,0))"></div>
    <img src="${uri('assets/logo_mark.png', 'image/png')}" style="position:absolute;left:400px;top:350px;width:280px">
    <img src="${uri('assets/logo_word.png', 'image/png')}" style="position:absolute;left:300px;top:665px;width:480px">
    <div class="c" style="top:905px;font-weight:800;font-size:104px;line-height:1.06;letter-spacing:-1px">Birinchi 4 ta dars —<br><span style="color:var(--gold);font-size:168px;letter-spacing:2px">BEPUL</span></div>
    <div class="c" style="top:1258px"><span style="display:inline-block;background:var(--violet);border:4px solid #cdb8ff;border-radius:99px;padding:24px 48px 26px;font-weight:700;font-size:50px;line-height:1.1">Profil havolasidan boshlang →</span></div>
    ${handle ? `<div class="c" style="top:1408px;font-weight:700;font-size:46px;line-height:1.1;color:#e6dcff">Telegram: ${handle}</div>` : ''}`],
  'variant/frame5_imtihon_formatidagi': ['input/frame5.jpg', FIVE('4 ta imtihon testi')],
};
function FIVE(exam) { return `<div class="cap" style="right:80px;top:265px;font-size:72px"><b>12 ta</b> Lektion</div><div class="cap" style="right:80px;top:415px;font-size:72px"><b>${exam.slice(0, 4)}</b>${exam.slice(4)}</div><div class="cap" style="right:80px;top:565px;font-size:72px;background:#6d3df0;color:#fff">AI Ustoz</div>`; }
(async () => {
  fs.mkdirSync(D + '/output/variant', { recursive: true });
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  for (const [n, [bg, html]] of Object.entries(frames)) {
    await p.setContent(`<!doctype html><meta charset=utf-8><style>${css}</style><img class=bg src="${uri(bg, bg.endsWith('png') ? 'image/png' : 'image/jpeg')}">${html}`);
    await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(150);
    const bad = await p.evaluate(() => [...document.querySelectorAll('.cap,.bub,.c')].map(e => e.getBoundingClientRect()).filter(r => r.left < 0 || r.right > 1080 || r.top < 240 || r.bottom > 1600).length);
    await p.screenshot({ path: `${D}/output/${n}.png` }); console.log(n, bad ? 'OUTSIDE SAFE ZONE' : 'ok');
  }
  await b.close();
})();
