# FitCoach

Shaxsiy mashq ilovasi (Android). Internet kerak emas, maʼlumotlar faqat telefonda saqlanadi.

- `src/logic.js`: rejalar, hisob-kitob, kun almashishi, murabbiy javoblari (ekransiz, testlanadi)
- `src/main.js`: ekranlar, `src/device.js`: bildirishnoma, tebranish, ovoz, zaxira nusxa
- `android/`: Android loyihasi (Capacitor 8)

```bash
npm install
npm run dev        # brauzerda koʻrish
npm test           # testlar
npm run android    # oʻzgarishlarni Android loyihasiga oʻtkazish
cd android && ./gradlew assembleRelease
```

Yangilanish eski ilova ustiga oʻrnatilishi uchun **oʻsha imzo kaliti** kerak: `fitcoach.jks` va `keystore.properties` fayllarini
`android/` papkasiga qoʻying (gitga qoʻshilmaydi) va `android/app/build.gradle` dagi `versionCode` ni oshiring.
