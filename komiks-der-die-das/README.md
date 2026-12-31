# Jonli komiks: «Soat 00:40. Bitta der / die / das...»

- `reel-28s.mp4`: tayyor Reel (1080×1920, 30 fps, 28 s). `reel-28s-imtihon-testi.mp4`: 5-kadrda «4 ta imtihon testi».
- `namuna-8s.mp4`: birinchi namuna. `pack/`: 6 ta yozuvli kadr va CapCut jadvali.
- `ekran/`: ilovaning haqiqiy «AI Ustoz → Sprechen» ekrani (undagi suhbat namuna sifatida kiritilgan).

Qayta yigʻish: bir papkaga `a.jpg … f.jpg` (= `pack/input/frame1 … 6.jpg`), `ekran/*.png` va skriptlarni qoʻying;
`isnet-general-use.onnx` (rembg v0.0.0) → `isnet.onnx`. Keyin `fonts.py`, `fix.py`, `seg.py` (a, b; xuddi shunday c, d, e), `prep.py`, `prep2.py`,
`node sprites.cjs sp`, `snd2.py`, `reel.py 0 1` va ffmpeg (`g/%04d.jpg` + `reel.wav`).
