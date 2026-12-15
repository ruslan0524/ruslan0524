# Zakovat o'quv markazi tizimi

Talabalar, guruhlar, davomat va to'lovlarni boshqarish uchun veb-tizim va Telegram bot.

## Yangilash tartibi (v77.1 dan boshlab — MAJBURIY)

Server ishga tushishda migratsiya avtomatik bajarilmaydi. Bajarilmagan migratsiya bo'lsa, `web` va `bot`
ishga tushmaydi (bu ataylab: yangi kod eski bazada ishlab, ma'lumotni buzmasligi uchun).

1. Yangi kodni ALOHIDA papkaga ochish: `/root/zakovat-staging`.
2. `bash /root/zakovat-staging/ops/staging_check.sh` — production nusxasida sinov (production'ga tegmaydi).
3. Natija ko'rib chiqilib tasdiqlangandan keyin kodni `/root/zakovat` ga ko'chirish (`Caddyfile` va `.env` ga tegmasdan)
   va `bash /root/zakovat/ops/deploy.sh` — backup, reja, «ha», migratsiya, tekshiruv.

Moliya sozlamalari (`.env`, v78): `BILLING_V2_FROM=YYYY-MM` — yangi qoidalar shu oydan (bo'sh — hammasi eski qoida);
`BILLING_ENGINE=v1` — v77.1 hisobiga tez qaytish (migratsiyasiz). Har oy boshida: `manage.py close_months --previous --apply`.

`docker compose up -d --build` ni yangilash uchun ISHLATMANG. Backup tizimi: `ops/backup/README.md`.

## Onlayn to'lov havolalari (Payme / Click, ixtiyoriy)

`.env` ga qo'shing: `PAYME_MERCHANT_ID=...`, `CLICK_SERVICE_ID=...`, `CLICK_MERCHANT_ID=...`
(Payme kabinetida to'lov maydoni nomi boshqacha bo'lsa — `PAYME_ACCOUNT_FIELD`, standart `enrollment_id`).
Bot ota-ona va o'quvchiga «💳 To'lov qilish» tugmasini ko'rsatadi; havola summa va yozilish raqamini o'z ichiga oladi.
Pul tushganini Payme/Click kabinetidan ko'rib, xodim «To'lov qabul qilish» orqali qayd etadi (kvitansiya shu yerdan).

## 1. Tayyorgarlik

1. Serverga Docker va Docker Compose o'rnatiladi.
2. Telegram'da @BotFather orqali yangi bot yaratiladi va **token** olinadi.
3. Loyiha papkasida `.env` fayli yaratiladi:

```
DJANGO_SECRET_KEY=uzun-tasodifiy-kalit-shu-yerga
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=sizning-domeningiz.uz
DJANGO_CSRF_ORIGINS=https://sizning-domeningiz.uz
POSTGRES_PASSWORD=kuchli-parol
BOT_TOKEN=BotFather-bergan-token
```

## 2. Ishga tushirish

Loyiha papkasida `.env` fayliga quyidagilarni qo'shing (DOMEN o'rniga o'z manzilingiz):

```
DOMAIN=zakovat.duckdns.org
DJANGO_ALLOWED_HOSTS=zakovat.duckdns.org
DJANGO_CSRF_ORIGINS=https://zakovat.duckdns.org
PORTAL_URL=https://zakovat.duckdns.org/tg/
DJANGO_DEBUG=0
```

Keyin:

```
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
```

Brauzerda `https://DOMEN/admin/` ochiladi va superuser bilan kiriladi.

## 3. Birinchi sozlash

1. Admin panelda **Kurslar** bo'limida kurslar va narxlar kiritiladi.
2. **Foydalanuvchilar** bo'limida o'qituvchi va moliya xodimlari qo'shiladi (telefon raqami bilan).
3. **Guruhlar** yaratiladi, o'qituvchi va jadval belgilanadi.
4. **Talabalar** qo'shiladi va guruhga yoziladi.
5. To'lovlar **To'lovlar** bo'limida qayd etiladi. Talabaning qarzi avtomatik hisoblanadi.

## 4. Telegram bot

Xodim botga `/start` yozadi va telefon raqamini yuboradi. Raqam tizimdagi raqam bilan mos kelsa, akkaunt ulanadi.

- `/qarzdorlar`: qarzdor talabalar ro'yxati (faqat admin va moliya xodimlari uchun)

## 5. Talaba portali (Telegram Mini App)

- Talaba botga telefon raqamini yuboradi, so'ng `/kabinet` buyrug'i bilan kabinetni ochadi.
- Kabinetda guruh, jadval, davomat va to'lovlar ko'rinadi.
- Ma'lumot Telegram imzosi bo'yicha tekshiriladi, boshqa talabaning ma'lumotini ko'rib bo'lmaydi.
- Mini App ishlashi uchun `.env` ga `PORTAL_URL=https://sizning-domeningiz/tg/` qo'shiladi (HTTPS shart).

Testlarni ishga tushirish: `docker compose exec web python manage.py test core`

## v79: CSS, navbat va kirish
- Tailwind CSS oldindan yig'ilgan (`core/static/core/tw.css`). Shablon klasslarini o'zgartirgan dasturchi: `bash ops/build_css.sh` va natijani qo'shing. Serverda build kerak emas.
- Telegram xabarlarini bot konteyneri navbatdan yuboradi: bot to'xtab tursa xabarlar navbatda saqlanadi va bot qaytgach yuboriladi.
- Xodimlar `/kirish/` sahifasidan login va parol bilan kirishadi; bot havolasi bir marta ishlaydi.

## Kelgusi bosqichlar

- Botda davomat belgilash
- Click va Payme orqali avtomatik to'lov

## Muhim eslatma

Ma'lumotlar bazasini muntazam zaxiralang (backup). Parollar va `.env` faylini hech kimga bermang va Git'ga yuklamang.

## Admin sifatida botga ulanish

1. Superuser yarating (`createsuperuser`), u avtomatik admin bo'ladi.
2. Telefon raqamini belgilang:
   ```
   docker compose exec web python manage.py set_admin LOGIN +998901234567
   ```
   Moliya xodimi uchun oxiriga `--finance` qo'shing.
3. Botda `/start` → **Admin** → telefon raqamini yuboring.
4. Pastdagi **Kabinet** tugmasi boshqaruv panelini ochadi.

## Botdan boshqarish (admin va moliya xodimi)

- **➕ O'quvchi:** ism, telefon, ota-ona telefoni, fanlarni belgilab «💾 Saqlash». Dars vaqti to'qnashsa, qabul qilinmaydi.
- **➕ Fan** (faqat admin): nomi, oylik narxi, davomiyligi.
- **➕ Guruh** (faqat admin): fan, guruh nomi, ustoz, dars jadvali («Du-Chor-Ju 18:00»), boshlanish sanasi.
- Har bir qadamni `/cancel` bilan to'xtatish mumkin.

## Veb panel (admin)

- Botda admin menyusidagi **🌐 Kabinet** tugmasi veb panelni (`PORTAL_URL`) Telegram ichida ochadi.
- `.env` da `PORTAL_URL=https://zakovatmarkazi.duckdns.org/tg/` bo'lishi shart (`/portal/` emas).
- Ustozlar va boshqa amallar veb panelda qo'shiladi (Boshqa → Ustozlar).

## Davomat qoidalari

- Ustoz davomatni faqat dars kuni va vaqtida belgilaydi: dars boshlanishidan 15 daqiqa oldin dan 3 soat ichida.
- Ustoz hammasini belgilab **Yuborish** ni bosadi (bir marta). Shundan keyin davomat qulflanadi.
- Qulflangan davomatni faqat admin tahrirlaydi. Admin va moliya xodimi istalgan vaqtda tahrirlay oladi.
- Bot va veb panelda bir xil qoida ishlaydi.

## Davomat (bot)

- Dars vaqtida guruhni tanlang. Har bir talaba uchun **✅ Keldi** yoki **❌ Kelmadi** ni bosing.
- Sababli yoki kechikkan talaba uchun `/sababli` yozing: guruh → talaba → sabab matni (kechikkan bo'lsa «kech»).
- Hammasi belgilangach **📨 Yuborish** (bir marta). Shundan keyin faqat admin tahrirlaydi.
- Ustoz, talaba va ota-ona menyusida **🌐 Veb panel** (yoki kabinet) tugmasi bor.

## To'lovni tahrirlash va test natijalari

- **To'lovni tuzatish** (faqat admin): veb panelda profil → to'lov yonidagi ✏️. Talaba, summa, usul yoki izoh o'zgartiriladi, sabab majburiy. Oldingi qiymatlar **To'lov tahriri** tarixida saqlanadi (Django admin → To'lovlar → tahrir sahifasi). Bekor qilingan to'lov tahrirlanmaydi.
- **Test natijalari**: Django admin → **Testlar** bo'limida test (guruh, nomi, sana, maksimal ball) yaratiladi va talabalar balli shu yerda kiritiladi. Talaba faqat o'z guruhining testiga ball olishi mumkin.
- **Reyting**: guruhdagi o'rin barcha testlarning o'rtacha foizi bo'yicha hisoblanadi. Teng natijada bir xil o'rin beriladi. Natijasi yo'q talaba reytingga kirmaydi.
- O'quvchi kabinetida (Telegram Mini App) faqat **o'zining** o'rni va natijalari ko'rinadi.

Testlarni ishga tushirish: `docker compose exec web python manage.py test core`

## O'rnatish eslatmasi (v33)

- Yangi migratsiya yo'q. Oddiy yangilash yetarli: `docker compose up -d --build`.

## Bot va veb panel (v34)

- Botda 3 ta tugma: 🌐 Boshqaruv paneli, 📊 Hisobot / Statistika, ⚙️ Sozlamalar / Yordam.
- Boshqaruv amallari veb panelda: o'quvchi, guruh, fan, to'lov, davomat, reyting, testlar.

## v38: oylik to'lov eslatmasi (server cron)

Eslatma har oyning 20-sanasi soat 10:00 da ota-onalarga yuboriladi. Serverda (SSH orqali, `root` sifatida):

```bash
crontab -e
```

Ochilgan fayl oxiriga bitta qator qo'shing:

```
0 10 20 * * cd /root/zakovat && docker compose exec -T web python manage.py send_payment_reminders >> /var/log/zakovat-reminders.log 2>&1
```

Tekshirish (xabar yubormaydi, faqat ro'yxatni ko'rsatadi):

```bash
cd /root/zakovat && docker compose exec -T web python manage.py send_payment_reminders --dry-run
```

Server vaqt zonasi Toshkent bo'lishi kerak: `timedatectl` bilan tekshiring. Aks holda `TIME_ZONE` sozlamasiga qarab 10:00 boshqacha bo'lishi mumkin.

## Avtomatik eslatmalar (cron)

Qarzdorlarga bot orqali eslatma — serverda crontab (`crontab -e`):

```
# Har oyning 15-kuni soat 09:00 da qarzdorlarga eslatma
0 9 15 * * cd /root/zakovat && docker compose exec -T web python manage.py send_payment_reminders >> /root/reminders.log 2>&1
```

Tekshirish (xabar yubormasdan): `docker compose exec web python manage.py send_payment_reminders --dry-run`

## PostgreSQL

Ishlab chiqarishda `docker-compose.yml` dagi `db` (postgres:16) ishlatiladi; `POSTGRES_HOST` o'rnatilsa, Django PostgreSQL'ga ulanadi.
