# Lernify Reel (23 s, 1080x1920, 30 fps)
Remotion project. Edit and re-render.
- `src/timeline.ts` — scene times, Uzbek texts (`[gold]` marks gold words), highlight rectangles, handle.
- `src/Lernify.tsx` — animation (background, headline, 3D phone, logo, final screen).
- `assets/screens/*.png` — phone crops from the supplied screenshots (not redrawn). `assets/brand/logo.png` — logo crop.
- `assets/audio/` — music/SFX slot, see its README.
- Commands: `npm install`, `npm run studio` (preview), `npm run render` (-> output/lernify_reel_1080x1920.mp4), `npm run still -- <dir> 5.5,12`, `npm run mux -- music.mp3`.
- Render uses concurrency 1 (higher drops text frames in this environment).

## Audio + Instagram export
- `python3 scripts/synth_audio.py` — generates the music (`assets/audio/music/lernify_theme.wav`) and SFX (`assets/audio/sfx/*.wav`) procedurally (numpy, no external samples); the cue sheet (`CUES`) is in that script and `assets/audio/cues.json`.
- `node scripts/finalize.mjs [music.wav] [sfx_track.wav]` — mix, -14 LUFS, H.264 High 1080x1920, AAC 48 kHz, faststart -> `output/lernify_reel_instagram.mp4`. Replace the generated music with your own licensed track by passing its path.

## Cinema versiyasi (LernifyCinema)
- `docs/storyboard.md` — 4 ta skrinshotning tahlili va storyboard.
- `src/cinema.ts` — sahna vaqtlari, fokus kalitlari (qaysi UI elementga kamera boradi), bosilish nuqtalari, matnlar. `src/Cinema.tsx` — animatsiya (3D HALLO, kamera fokusi, spotlight, 3D belgilar, motion blur).
- Render: `BLUR=8 node scripts/render.mjs` (~45 daqiqa, motion blur bilan; `BLUR=0` tez), so'ng `node scripts/finalize.mjs` -> `output/lernify_cinema_instagram.mp4`.

## 4K workflow (raw screenshots)
Raw 720x1570 screens live in `assets/screens_raw/`; `assets/screens4k/` holds x3 upscaled copies (regenerate before rendering).
Scene times: Bosh 3-6.6, Grammatika 6.6-10.2, Yutuqlar 10.2-13.8, Lug'at + Lektionstest 13.8-19, Final 19-23.
Render: `SCALE=2 BLUR=6 WORKERS=2 node scripts/render_parallel.mjs` then `node scripts/finalize.mjs`
Outputs: `output/lernify_cinema_4k_2160x3840.mp4` (master) and `output/lernify_cinema_instagram_1080x1920.mp4` (upload).
Note: Bosh sahifa has no raw screenshot yet (uses the old, softer crop).
