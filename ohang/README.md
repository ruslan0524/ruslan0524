# Ohang

Kompyuteringizda ishlaydigan ovoz studiyasi: matndan ovoz, bir necha ovozli dialog, audiodan matn (TXT, SRT), tarix va skriptlar uchun API.

Ikki xil ovoz bor:

- **Tabiiy**: Gemini ovozlari, oʻzbekcha ham. [OpenRouter](https://openrouter.ai/settings/keys) yoki [Google AI Studio](https://aistudio.google.com/apikey) kaliti va internet kerak. Matn shu xizmatlarga yuboriladi, har yozuv oʻsha hisobdan yechiladi.
- **Kalitsiz**: kompyuterning oʻzida, bepul, oʻzbekchasiz.

Kalit ilovaning oʻzida kiritiladi va `data/key.txt` faylida ochiq matn holida saqlanadi. `data/` papkasini hech kimga yubormang.

## Windows

1. [Node.js](https://nodejs.org) 20 yoki yangiroq oʻrnatilgan boʻlsin.
2. `start.cmd` ni ikki marta bosing. Birinchi safar modellar yuklanadi: taxminan 770 MB, diskda 500 MB qoladi.
3. Brauzerda http://127.0.0.1:4747 ochiladi. Toʻxtatish: qora oynani yoping.

macOS, Linux: `npm install && npm run setup && npm start`. Sinovlar: `npm test`.

Audio va tarix `data/` papkasida. Server faqat shu kompyuterdan ochiladi.

## Chegaralar

- Kalitsiz ovozlar 31 tilda, oʻzbekchasi yoʻq. Audiodan oʻzbekcha matn olish taxminiy.
- Oʻz ovozingizdan nusxa olish yoʻq: tayyor ovozlar bor.

## Litsenziyalar

- [Supertonic 3](https://huggingface.co/supertone-oss-archive/supertonic-3) (ovozlar): OpenRAIL-M. Tijoriy foydalanish mumkin, lekin tinglovchiga ovoz sunʼiy ekani aytilishi kerak. Ovozlarning ismlari shu ilovada qoʻyilgan.
- Whisper (MIT), Silero VAD (MIT), sherpa-onnx (Apache 2.0), lamejs (LGPL 3.0), Onest shrifti (OFL).
