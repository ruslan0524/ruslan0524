# PANDI — THE WORLD ADVENTURER 🐼🌍

Bolalar (8–12 yosh) uchun o‘yin-kulgili, ta’limiy 3D animatsion seriya ishlab chiqarish tizimi: YouTube Shorts, 9:16, 1080×1920, 30–60 s, o‘zbek tilida. Seriya qoidalari: [`series/bible.md`](series/bible.md), yo‘l xaritasi: [`series/roadmap.json`](series/roadmap.json).

## Nima ishlaydi va nima ishlamaydi (halol holat)

| Bosqich | Holat |
|---|---|
| Xarakter spetsifikatsiyasi, epizod/sahna/dialog boshqaruvi, prompt yig‘ish, validatsiya | ✅ ishlaydi, sinalgan |
| `plan`: brief → epizod qoralamasi, ssenariy, storyboard, ovoz qatorlari, ovoz dizayni | ✅ ishlaydi (shablon asosida; matnni AI yozmaydi) |
| **Video (lokal 3D, `VIDEO_PROVIDER=local3d`)** | ✅ **haqiqiy**: Remotion + Three.js, kalit shart emas. **Pixar-darajali AI-video emas**: o‘zimiz qurgan stilizatsiya qilingan toon-3D |
| Ovoz (`VOICE_PROVIDER=import`) | ✅ haqiqiy ElevenLabs o‘zbekcha klip­lari `assets/voice/<epizod>/` da (ep01: 13 ta) |
| SFX + musiqa | ✅ protsedurali sintez (`pipeline/synth.py`); professional musiqa emas |
| Miks, MP4 montaj, SRT subtitr, `qc` hisoboti | ✅ ishlaydi |
| `IMAGE_PROVIDER=openai`, `VOICE_PROVIDER=elevenlabs` (REST), `VIDEO_PROVIDER=http` | ⚠️ kod bor, **kalit yo‘qligi sababli sinalmagan** |
| `mock` adapterlar | faqat jarayonni sinash uchun; natija **MOCK** deb belgilanadi va `assemble` ogohlantiradi |

Referens rasm (foydalanuvchining asosiy panda surati) berilmagan. Pandi dizayni `characters/pandi.json` dagi matnli spetsifikatsiya va `src/characters/Pandi3D.tsx` modelidan olingan.

## O‘rnatish
```bash
cd pandi-world
npm install
cp .env.example .env        # lokal render uchun kalit shart emas
# Talab: Node 20+, Python 3 + numpy, FFmpeg, Chromium (CHROME_PATH)
```

## Epizodni yig‘ish
```bash
node pipeline/cli.mjs build ep01   # validate → prompts → voices → audio → video → assemble → subtitles → qc
# natija: output/ep01_9x16.mp4, output/ep01.uz.srt, build/ep01/qc.md
```
Alohida bosqichlar: `validate`, `prompts`, `images`, `voices`, `audio`, `video [--scene N]`, `assemble`, `subtitles`, `qc`, `status`, `plan`.
`npm run studio` — jonli ko‘rish. `node pipeline/stills.mjs <papka> 3,12,40 <Kompozitsiya>` — tezkor kadrlar.

## Epizodlar
- `ep00` — **1-qism** (pilot): Sayohat boshlanishi.
- `ep01` — **2-qism**: **Eyfel minorasining siri** (Parij): hook = uchib yurgan xarita; tulki savoli; 1889-yil Butunjahon ko‘rgazmasi; Sena daryosi; shamol xaritani uchirib ketadi; xarita Misrni ko‘rsatadi; bolalarga savol.

## Tuzilma
```
series/bible.md, roadmap.json   # seriya qoidalari va 8 epizodli yo‘l xaritasi
briefs/epNN.json                # yangi epizod briefi (manzil, g‘oya, faktlar, qahramonlar)
characters/*.json               # DOIMIY xarakter spetsifikatsiyalari; reference/ — referens rasm
episodes/epNN.json              # sahnalar, dialoglar, education (faktlar+manba), SFX vaqtlari
episodes/epNN.timing.json       # ovoz davomiyliklari
pipeline/                       # CLI, plan, prompts, spec, qc, subtitles, assemble; providers/ (adapterlar)
src/                            # Remotion 3D: Pandi3D, sahnalar (scenes/, scenes/ep01/), overlay, registr
assets/{voice/<ep>,sfx,audio}/  # ovoz, SFX, musiqa
build/, output/                 # oraliq fayllar va yakuniy MP4/SRT
```

## Vizual izchillik
1. `characters/pandi.json` — `never_change` bilan qulflangan dizayn.
2. `pipeline/prompts.mjs` har sahna promptiga xarakter tavsifi, qizil ryukzak, uslub, muhit, kamera, yorug‘lik, ifoda, harakatni majburiy kiritadi (faqat sahnadagi qahramonlar: `scene.characters`).
3. Lokal renderda Pandi **bitta komponent** (`Pandi3D.tsx`); `qc` ryukzak o‘chirilmaganini kod darajasida tekshiradi.
4. Tashqi AI adapterlariga referens rasmlar har so‘rovga biriktiriladi.

## Sifat nazorati (`node pipeline/cli.mjs qc epNN`)
Yozuvlar (taglavha va oxirgi savol) faqat pastki zonada, bir vaqtda bitta. Avtomatik: format, davomiylik, hook (3 s), pauzalar, faktlar manbasi, tushuncha/qiymat/savol, savol bilan yakun, balandlik (LUFS/peak), musiqa-ovoz nisbati, Pandi izchilligi (kod). **MANUAL** (inson tekshiradi, avtomatik «o‘tdi» emas): kadrlarda Pandi ko‘rinishi, tabiiy o‘zbekcha, bolaga tushunarlilik, yakuniy taassurot.

## Kerakli API kalitlari
- Lokal 3D video: kalit **kerak emas**.
- Yangi ovoz: ElevenLabs (`ELEVENLABS_API_KEY`, REST adapteri sinalmagan; hozirgi ovozlar konnektor orqali yaratilib `import` bilan ulangan).
- Rasm: `OPENAI_API_KEY`. Tashqi AI-video: `VIDEO_API_URL`, `VIDEO_API_STATUS_URL`, `VIDEO_API_KEY`.

## Keyingi epizod yaratish
1. `briefs/ep02.json` ni to‘ldiring (manzil, g‘oya, **manbali** faktlar, tushuncha, qiymat, savol, yangi qahramon).
2. `node pipeline/cli.mjs plan ep02` → `episodes/ep02.json` (qoralama), `build/ep02/plan/{script,storyboard,voice_lines,sound_design}.md`.
3. Dialoglarni yozing (`TODO`), faktlarni tekshirib `education.facts[].verified/sources/checked` ni to‘ldiring.
4. Ovoz: ElevenLabs'da `tts` matnlarini yarating va `assets/voice/ep02/<dialog_id>.mp3` ga qo‘ying (yoki `VOICE_PROVIDER=elevenlabs`), `node pipeline/cli.mjs voices ep02`.
5. Sahna kodi: `src/scenes/ep02/Scenes.tsx` (Pandi3D/Fox, `props.tsx`, `ParisSet` kabi to‘plamlarni qayta ishlating), `src/registry.tsx` ga bitta qator.
6. `node pipeline/cli.mjs build ep02`, so‘ng `qc` dagi MANUAL bandlarni ko‘rib chiqing.

## Cheklovlar
- Stilizatsiya qilingan toon-3D, Pixar-darajali detallangan mo‘yna emas; kinematik sifat uchun tashqi AI-video adapteri kerak.
- Lab-sinxronlash fonema-darajali emas (og‘iz ovoz davomiyligiga bog‘langan).
- Yangi muhit/harakat uchun sahna kodini qo‘lda yozish kerak (`plan` faqat qoralama beradi).
- Ovozni **tinglash** va dialog tabiiyligini baholash inson ishi; faqat o‘lchovlar tekshirilgan.
- Parallel render (`concurrency > 1`) taglavhani tushirib yuboradi: `concurrency: 1`. Epizod ~6 daqiqa renderlanadi.
- Roadmap 2–8 epizodlarining faktlari hali tekshirilmagan.

## Qo‘shimcha manba: sculta-3d

- Repo: github.com/wrong-nebula/sculta
- npm paketi: `sculta-3d`
- Litsenziya: GPL-3.0 (bepul, mijoz ishlari uchun ham)

Eslatma: bu loyiha hozircha `sculta-3d` ni ishlatmaydi. Faqat havola sifatida qo‘shildi. Agar kodga ulansa, GPL-3.0 shartlarini (manba ochiq bo‘lishi) tekshiring.
