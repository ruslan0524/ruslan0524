# Ohang

Kompyuteringizda ishlaydigan ovoz studiyasi: matndan ovoz, bir necha ovozli dialog, audiodan matn (TXT, SRT), tarix va skriptlar uchun API.

Ikki xil ovoz bor:

- **Tabiiy**: Gemini ovozlari, oʻzbekcha ham. [OpenRouter](https://openrouter.ai/settings/keys) yoki [Google AI Studio](https://aistudio.google.com/apikey) kaliti va internet kerak. Matn shu xizmatlarga yuboriladi, har yozuv oʻsha hisobdan yechiladi.
- **Kalitsiz**: kompyuterning oʻzida, bepul, oʻzbekchasiz.

Kalit ilovaning oʻzida kiritiladi va `data/key.txt` faylida ochiq matn holida saqlanadi. `data/` papkasini hech kimga yubormang.

## Video uchun ovoz

- **Uslub**: 6 ta tayyor uslub, ohang, erkin koʻrsatma, tezlik (0,8–1,3) va pauza. Yoqqan sozlamani nom bilan saqlab qoʻyasiz.
- **Oʻzbekcha oʻqilishi**: son, sana, yil, foiz, pul, oʻlchov va qisqartmalar soʻzga aylanadi (`uzbek.mjs`). «Talaffuz lugʻati»ga oʻz soʻzlaringizni qoʻshasiz, u shu brauzerda saqlanadi.
- **Boʻlaklar**: matn abzats va gaplar boʻyicha 450 belgigacha (oʻz ovozingizda 280) boʻlinadi, bir vaqtda uchtasi yaratiladi. Har boʻlak tayyor boʻlishi bilan saqlanadi va alohida qayta yaratiladi. Matn tahrirlansa, faqat oʻzgargan boʻlaklar uchun pul ketadi.
- **Tekin oʻzgarishlar**: tezlik, pauza, jimlikni kesish va balandlik (−16 LUFS) brauzerda qoʻllanadi, yangi soʻrov ketmaydi.
- **Eksport**: WAV (48 kHz), MP3, SRT. Subtitr vaqti audiodagi haqiqiy pauzalardan olinadi.
- **Narx** taxminiy: 2027-yil yanvar narxlari `public/studio.js` dagi `PRICE` da turadi.
- Limit yoki uzilishda boʻlak 4, 12 va 30 soniyadan keyin oʻzi qayta uriniladi.

## Oʻz ovozingiz

**Ovozim** boʻlimida ekrandagi matnni oʻqib yozasiz yoki 8–30 soniyalik audio tanlaysiz. Keyin shu ovoz ovozlar roʻyxatida chiqadi, dialogda ham ishlaydi.

- Faqat OpenRouter kaliti bilan ishlaydi. Model: Fish Audio S3 Pro, 1 million belgi 15 dollar (2027-yil yanvar narxi).
- Namuna `data/voices/` papkasida saqlanadi va har yozuvda OpenRouter orqali Fish Audio'ga yuboriladi.
- Faqat oʻz ovozingiz yoki egasi rozi boʻlgan ovozdan nusxa oling.
- Tayyor uslublar bu ovozga taʼsir qilmaydi, u namunadagi kabi gapiradi. Ohang va uslub koʻrsatmasi yuboriladi.

## Telefon (Android)

`phone/` papkasi xuddi shu sahifani kompyutersiz ishlaydigan ilovaga aylantiradi: tabiiy ovozlar, dialog, oʻz ovozingiz, tarix. Kalitsiz ovozlar va audiodan matn olish unda yoʻq. Kalit va yozuvlar ilova xotirasida turadi, ilova oʻchirilsa ular ham oʻchadi.

Yigʻish: `npm install`, keyin `phone/` ichida `npm install && npm run android`, soʻng `phone/android` ichida `./gradlew assembleRelease`. Imzo uchun `phone/android/keystore.properties` (`storeFile`, `password`) va kalit fayli kerak, ular gitga kirmaydi.

## Windows

1. [Node.js](https://nodejs.org) 20 yoki yangiroq oʻrnatilgan boʻlsin.
2. `start.cmd` ni ikki marta bosing. Birinchi safar modellar yuklanadi: taxminan 770 MB, diskda 500 MB qoladi.
3. Brauzerda http://127.0.0.1:4747 ochiladi. Toʻxtatish: qora oynani yoping.

macOS, Linux: `npm install && npm run setup && npm start`. Sinovlar: `npm test`.

Audio va tarix `data/` papkasida. Server faqat shu kompyuterdan ochiladi.

## Kalit xavfsizligi

Kalit faqat shaxsiy foydalanish uchun qurilmada saqlanadi. Loyiha ommaga ochilsa, kalitni sahifaga bermang: soʻrovlar foydalanuvchini tanib, sarfini cheklaydigan backend proxy orqali ketsin.

## Chegaralar

- Kalitsiz ovozlar 31 tilda, oʻzbekchasi yoʻq. Audiodan oʻzbekcha matn olish taxminiy.
- Oʻz ovozingizning oʻzbekcha talaffuzi ishlab chiquvchi tomonidan kafolatlanmagan, sinab koʻring.

## Litsenziyalar

- [Supertonic 3](https://huggingface.co/supertone-oss-archive/supertonic-3) (ovozlar): OpenRAIL-M. Tijoriy foydalanish mumkin, lekin tinglovchiga ovoz sunʼiy ekani aytilishi kerak. Ovozlarning ismlari shu ilovada qoʻyilgan.
- Whisper (MIT), Silero VAD (MIT), sherpa-onnx (Apache 2.0), lamejs (LGPL 3.0), mpg123-decoder (MIT, ichida mpg123 LGPL 2.1), Onest shrifti (OFL).
