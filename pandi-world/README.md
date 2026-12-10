# Pandi: World Adventure 🐼🌍

Bir xil ko‘rinishdagi 3D animatsion qahramon **Pandi** bilan epizodlar seriyasini (YouTube Shorts, 9:16, 1080×1920, o‘zbek tilida) ishlab chiqarish tizimi.

## Nima ishlaydi va nima ishlamaydi (halol holat)

| Bosqich | Holat |
|---|---|
| Xarakter spetsifikatsiyasi, epizod/sahna/dialog boshqaruvi, prompt yig‘ish | ✅ ishlaydi, sinalgan |
| **Video (lokal 3D render, `VIDEO_PROVIDER=local3d`)** | ✅ **haqiqiy**: Remotion + Three.js, kalit shart emas. Bu **Pixar-darajali AI-video emas**: o‘zimiz qurgan stilizatsiya qilingan toon-3D model (Pandi har kadrda aynan bir xil) |
| Ovoz (`VOICE_PROVIDER=import`) | ✅ haqiqiy: ElevenLabs'da yaratilgan 6 ta o‘zbekcha klip `assets/voice/` da |
| SFX + musiqa | ✅ protsedurali sintez (`pipeline/synth.py`): original, litsenziya muammosi yo‘q; professional musiqa emas |
| Miks va MP4 montaj (FFmpeg) | ✅ ishlaydi |
| `IMAGE_PROVIDER=openai`, `VOICE_PROVIDER=elevenlabs` (REST), `VIDEO_PROVIDER=http` | ⚠️ kod yozilgan, **kalit yo‘qligi sababli sinalmagan** |
| `mock` adapterlar | faqat jarayonni sinash uchun; natijaga **MOCK** deb belgi qo‘yiladi va `assemble` ogohlantiradi |

Referens rasm (foydalanuvchining asosiy panda surati) loyiha boshlanganda berilmagan edi. Pandi dizayni `characters/pandi.json` dagi matnli spetsifikatsiyadan va `src/characters/Pandi3D.tsx` modelidan olingan.

## O‘rnatish

```bash
cd pandi-world
npm install                 # Remotion, Three.js, React
cp .env.example .env        # kerakli kalitlarni to‘ldiring (lokal render uchun shart emas)
# Talab: Node 20+, Python 3 + numpy (musiqa/SFX), FFmpeg, Chromium (Remotion o‘zi yuklaydi yoki CHROME_PATH)
```

## 1-epizodni yig‘ish

```bash
node pipeline/cli.mjs build ep01        # validate → prompts → voices → audio → video → assemble
# natija: output/ep01_9x16.mp4
```

Alohida bosqichlar: `validate`, `prompts`, `images` (`--with-images` bilan `build` ichida ham), `voices`, `audio`, `video [--scene N]`, `assemble`, `status`.
`npm run studio` — Remotion Studio'da jonli ko‘rish. `node pipeline/stills.mjs <papka> 3,12,40` — tezkor kadrlar.

## Tuzilma

```
characters/pandi.json        # DOIMIY xarakter spetsifikatsiyasi (har promptga avtomatik kiradi)
characters/fox.json          # ikkinchi darajali xarakter
characters/reference/        # referens rasm shu yerga (pandi_main.png)
episodes/ep01.json           # sahnalar, dialoglar, kamera/yorug‘lik, SFX vaqtlari
episodes/ep01.timing.json    # ovoz davomiyliklari (voices bosqichi yozadi)
pipeline/                    # CLI, prompt yig‘uvchi, validatsiya, miks/montaj
pipeline/providers/{image,video,voice}/   # adapterlar (bitta interfeys, almashtiriladigan)
src/                         # Remotion 3D render: Pandi3D, sahnalar, taglavhalar, registr
assets/{voice,sfx,audio}/    # ovoz, SFX, musiqa
build/ , output/             # oraliq fayllar va yakuniy MP4
```

## Vizual izchillik qanday ta’minlanadi
1. `characters/pandi.json` — `never_change` ro‘yxati bilan qulflangan dizayn.
2. `pipeline/prompts.mjs` har bir sahna promptiga xarakter tavsifi, qizil ryukzak, uslub, muhit, kamera, yorug‘lik, ifoda va harakatni **majburiy** kiritadi.
3. Lokal renderda Pandi **bitta 3D komponent** (`Pandi3D.tsx`): barcha sahnalarda geometriya, rang va nisbat bir xil.
4. Tashqi AI adapterlariga referens rasmlar har so‘rovga avtomatik biriktiriladi (`reference_images`).

## Kerakli API kalitlari
- Lokal 3D video: **hech qanday kalit kerak emas.**
- Ovoz yaratish (`VOICE_PROVIDER=elevenlabs`): `ELEVENLABS_API_KEY`. Hozirgi ovozlar tayyor fayl sifatida bor, shuning uchun shart emas.
- Rasm generatsiya (`IMAGE_PROVIDER=openai`): `OPENAI_API_KEY`.
- Tashqi AI-video (`VIDEO_PROVIDER=http`): `VIDEO_API_URL`, `VIDEO_API_STATUS_URL`, `VIDEO_API_KEY` (adapterni xizmatingiz formatiga moslash kerak).

## Keyingi epizod yaratish
1. `node pipeline/cli.mjs new-episode ep02 "Misr sarguzashti"` — `episodes/ep02.json` va bo‘sh `ep02.timing.json` shablon.
2. `episodes/ep02.json` ni to‘ldiring: sahnalar (`location/environment/camera/lighting/expression/action`), dialoglar (`tts` matni bilan), `audio.sfx_events`.
3. Dialog uchun ovoz: `VOICE_PROVIDER=elevenlabs` bilan `node pipeline/cli.mjs voices ep02` yoki tayyor fayllarni `assets/voice/<dialog_id>.mp3` ga qo‘ying.
4. Yangi muhit/rekvizit kerak bo‘lsa `src/scenes/` da `Scene1..N` komponentlarini yozing (Pandi3D va Fox shu yerda qayta ishlatiladi), so‘ng `src/registry.tsx` ga **bitta qator** qo‘shing: `ep02: { data: makeEpisode(...), scenes: [...] }`.
5. `node pipeline/cli.mjs validate ep02 && node pipeline/cli.mjs build ep02`.
6. Remotion kompozitsiya nomi `episodes/ep02.json` dagi `composition` maydonidan olinadi (registr shu nom bilan kompozitsiya yaratadi).

## Cheklovlar
- Bu Pixar-sifatli “detallangan mo‘yna” emas: stilizatsiya qilingan toon-3D, kontur chiziqli. Sinematik fotorealistik sifat uchun tashqi AI-video adapteri ulanishi kerak.
- Lab-sinxronlash: og‘iz harakati ovoz davomiyligiga bog‘langan (ochiq/yopiq tsikl), fonema-darajali emas.
- Taglavha va ovozni **tinglab** tekshirish foydalanuvchi zimmasida (audio faqat o‘lchovlar bilan tekshirilgan: balandlik, peak, davomiylik).
- Parallel render (`concurrency > 1`) taglavha kadrlarini tushirib yuboradi (kuzatilgan): shuning uchun `concurrency: 1`.
- 1 ta epizod (58 s) ~6–8 daqiqa renderlanadi (4 yadroli mashina).

## Qo‘shimcha manba: sculta-3d

- Repo: github.com/wrong-nebula/sculta
- npm paketi: `sculta-3d`
- Litsenziya: GPL-3.0 (bepul, mijoz ishlari uchun ham)

Eslatma: bu loyiha hozircha `sculta-3d` ni ishlatmaydi. Faqat havola sifatida qo‘shildi. Agar kodga ulansa, GPL-3.0 shartlarini (manba ochiq bo‘lishi) tekshiring.
