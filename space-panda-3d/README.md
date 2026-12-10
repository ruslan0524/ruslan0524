# Space Panda 3D

Pandoʻsh koinotga uchadi: 40 soniyalik 3D multfilm. Remotion + Three.js (`@remotion/three`, `@react-three/fiber`, `@react-three/drei`).
Chiqish: `output/space_panda_16x9.mp4` (1920x1080) va `output/space_panda_9x16.mp4` (1080x1920).

## Tuzilishi
- `src/characters/SpacePanda3D.tsx` — 3D panda: sfera/kapsula geometriyasi, toon material + kontur, shisha shlem (`meshPhysicalMaterial`, shaffoflik), oq jetpack va olov zarrachalari, koʻz qisish, "O"/gapirish ogʻzi, qoshlar, qoʻl silkitish, suzish (`useCurrentFrame()` + `spring()`).
- `src/scenes/` — 5 sahna (`Scene1..5`), `props.tsx` (raketa, Oy, Yer, Saturn, begona, donut, bayroq, banner), `Rig.tsx` (kamera).
- `src/Overlays.tsx` — oʻzbekcha karaoke sarlavhalar, sanoq, oʻtish chaqnashi, "Obuna boʻling" tugmasi.
- `src/lib/cues.json` — barcha vaqt belgilari (ovoz, SFX, sahna voqealari) bir joyda.
- `tools/` — render, audio generatsiyasi, FFmpeg mikser.

## Talablar
Node 18+, `npm i`, Chromium (`/opt/pw-browsers/...` yoki `CHROME_PATH=...`), `ffmpeg`, Python 3 + numpy. Render dasturiy WebGL (ANGLE/SwiftShader) bilan ishlaydi, GPU shart emas.

## Buyruqlar
```
npm run test           # 5 soniyalik sinov (preview/), ikkala format
npm run audio          # SFX + musiqa yaratadi, ovozni joylaydi, mix.m4a ni yigʻadi
npm run render:16x9    # output/space_panda_16x9.mp4
npm run render:9x16    # output/space_panda_9x16.mp4
npm run studio         # Remotion Studio
```
Bir kadr: `node tools/stills.mjs out SpacePanda9x16:12.5`

## Audio
- Ovoz: `assets/audio/vo/s1..s5.mp3` (ElevenLabs, birinchi videodagi "Pnky" ovozi), joylashuvi `cues.json` → `voice`.
- Oʻz musiqangiz: `assets/audio/bgm.mp3` ni qoʻysangiz, avtomatik ishlatiladi. Fayl yoʻq boʻlsa, sintezator musiqa yaratiladi.
- Mikser: musiqa ovozdan ~12 dB past, bir xil ssatda; umumiy balandlik ~-14 LUFS.
