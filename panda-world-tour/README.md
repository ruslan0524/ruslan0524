# Panda world tour

45 soniyalik 2D multfilm: Panda Xitoydan Parij, Giza, Tokio orqali Samarqandga boradi. HTML5 SVG + Playwright + FFmpeg.

## Tuzilishi
- `src/characters/Panda.js` — qayta ishlatiladigan SVG rig (ko'z qisish, qosh, og'iz holatlari, qo'l silkitish, yurish/sakrash, ryukzak, kamera, shlyapa).
- `src/scenes/` — fonlar, yodgorliklar, 5 sahna; `src/map.js` — mini xarita; `src/main.js` — `renderFrame(t)`, bulut/samolyot o'tishlari, sarlavhalar.
- `src/index.html?fmt=16x9|9x16` — ikki format (9:16 da sarlavhalar pastki ~250px va o'ng ~140px dan tashqarida).
- `tools/render.mjs` (Node + Playwright -> FFmpeg), `tools/make_audio.py` (protsedurali BGM/SFX), `tools/mix_audio.sh`.

## Talablar
Node 18+, `playwright` (Chromium), `ffmpeg` (libx264, aac, libmp3lame), Python 3 + numpy.

## Buyruqlar
```
npm run preview        # 5 soniyalik sinov (preview/)
npm run render:16x9    # output/youtube_16x9.mp4  (1920x1080)
npm run render:9x16    # output/instagram_9x16.mp4 (1080x1920)
```
Audio: o'z `assets/audio/bgm.mp3` va/yoki `assets/audio/voiceover.mp3` fayllarini qo'ysangiz, ular ishlatiladi (ovoz paytida musiqa pasayadi). Yo'q bo'lsa, avtomatik yaratiladi.
Bitta kadr: `node tools/render.mjs --fmt 9x16 --from 12.5 --shot kadr.png`
