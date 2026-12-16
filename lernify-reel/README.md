# Lernify Reel (23 s, 1080x1920, 30 fps)
Remotion project. Edit and re-render.
- `src/timeline.ts` — scene times, Uzbek texts (`[gold]` marks gold words), highlight rectangles, handle.
- `src/Lernify.tsx` — animation (background, headline, 3D phone, logo, final screen).
- `assets/screens/*.png` — phone crops from the supplied screenshots (not redrawn). `assets/brand/logo.png` — logo crop.
- `assets/audio/` — music/SFX slot, see its README.
- Commands: `npm install`, `npm run studio` (preview), `npm run render` (-> output/lernify_reel_1080x1920.mp4), `npm run still -- <dir> 5.5,12`, `npm run mux -- music.mp3`.
- Render uses concurrency 1 (higher drops text frames in this environment).
