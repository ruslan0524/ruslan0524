# Xarajat tracker

Shaxsiy xarajat/daromad hisobi: **Telegram bot** + **REST API** (mobil ilova uchun), bitta umumiy baza.

```
backend/app/core   umumiy mantiq: modellar, parser, balans, hisobotlar
backend/app/api    FastAPI (mobil ilova uchun)
backend/app/bot    aiogram 3 (Telegram bot)
db/schema.sql      PostgreSQL sxemasi
mobile/            Flutter ilova (Asosiy, Tarix, Statistika, Qo'shish/Tahrirlash, oflayn sync)
```

## Lokal ishga tushirish (SQLite, Docker'siz)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp ../.env.example .env        # BOT_TOKEN va JWT_SECRET ni to'ldiring; DATABASE_URL qatorini o'chirsangiz SQLite ishlatiladi

pytest                                          # testlar
uvicorn app.api.main:app --reload               # API  -> http://localhost:8000/docs
python -m app.bot.main                          # bot (BOT_TOKEN kerak)
```

## Docker Compose (PostgreSQL bilan)

```bash
cp .env.example .env            # BOT_TOKEN, POSTGRES_PASSWORD, JWT_SECRET ni to'ldiring
docker compose up --build
```

## Mobil ilovani ulash

1. Botda `/link` yuboring, 6 xonali kod keladi (10 daqiqa amal qiladi).
2. Ilova `POST /auth/link {"code": "123456"}` yuboradi va `access_token` + `refresh_token` oladi.
3. Keyingi so'rovlarda `Authorization: Bearer <access_token>`; muddati tugasa `POST /auth/refresh`.

## API xulosasi

| Endpoint | Vazifasi |
|---|---|
| `GET /summary` | Asosiy ekran: hisoblar balansi, bugungi va oylik yig'indi |
| `GET/POST /transactions`, `PATCH/DELETE /transactions/{id}` | Tarix, filter (`date_from`, `date_to`, `category_id`, `account_id`, `type`), tahrirlash, o'chirish |
| `GET /accounts`, `GET /categories` | Ro'yxatlar |
| `GET /stats/monthly?year=&month=` | Oylik kirim/chiqim va kategoriyalar ulushi |
| `GET /sync?since=`, `POST /sync` | Oflayn sinxronizatsiya (UUID, `updated_at`, soft delete) |

Pul summalari JSON'da **satr** (`"25000.00"`) sifatida keladi, ilovada `double` ga o'giriladi (UZS uchun aniqlik yetarli).

## Bot buyruqlari

Matn: `25000 tushlik karta`, `1200000 oylik karta`, `taksi 15k`, `1.5 mln ijara`.
Tugmalar: `Bugungi hisobot`, `Oylik hisobot`, `Oxirgi amalni bekor qilish`. Buyruqlar: `/start`, `/link`, `/today`, `/month`, `/undo`.

## Mobil ilova (Flutter)

```bash
cd mobile
flutter pub get
flutter analyze && flutter test                 # tahlil va testlar
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000   # Android emulyator (kompyuterdagi localhost)
flutter run --dart-define=API_BASE_URL=http://192.168.1.10:8000  # haqiqiy telefon: kompyuteringiz IP'si
```

- **Ekranlar:** Asosiy (balans naqd/karta, bugungi xarajat, «+ Qo'shish»), Tarix (sana bo'yicha, kategoriya/hisob/tur filtri, tahrirlash, surib o'chirish + «Qaytarish»), Statistika (oylik kirim/chiqim, kategoriyalar ulushi, 6 oylik diagramma).
- **Oflayn:** balans va statistika telefondagi keshdan hisoblanadi. Internet yo'q paytda kiritilgan amallar saqlanadi va ulanganda yuboriladi (`POST /sync`), keyin serverdagi yangiliklar olinadi (`GET /sync?since=`).
- **Release:** `http://` faqat debug build'da ruxsat etilgan; ishlab chiqarishda serverni HTTPS ortiga qo'ying.
- **Haqiqiy server bilan tekshirish:** backend ishlayotganda va botdan `/link` kodi olingach:
  `LIVE_API_URL=http://localhost:8000 LIVE_CODE=123456 flutter test test/live_backend_test.dart`
