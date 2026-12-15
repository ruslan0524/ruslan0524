# Zakovat backup tizimi

Har kecha 03:15 (Toshkent vaqti) baza nusxasi olinadi, serverda **shifrlanadi** (restic) va
serverdan tashqaridagi bulutga (Backblaze B2) yuboriladi. Bulutda 30 kunlik tarix saqlanadi.
Har oyning 1-kuni 04:30 da eng so'nggi nusxa vaqtinchalik bazaga tiklanib tekshiriladi.
Har qanday xato — darhol Telegram xabari. Muvaffaqiyatli backup — qisqa kunlik hisobot.

| Fayl | Vazifasi |
| --- | --- |
| `backup.sh` | nazorat sonlari → `pg_dump -Fc` → dump tekshiruvi → SHA-256 → restic → 30 kunlik tozalash |
| `restore_test.sh` | restic'dan tiklash → SHA-256 → vaqtinchalik `postgres:16` konteyner (tarmoqsiz) → sonlarni solishtirish |
| `install.sh` | o'rnatish: `setup`, `init-repo`, `run-backup`, `run-restore`, `enable-timers`, `status` |
| `notify_failure.sh` | systemd xizmati umuman ishlamay qolsa Telegram xabari |
| `zakovat-backup.env.example` | `/etc/zakovat-backup.env` shabloni |
| `systemd/` | xizmat va jadval fayllari |

## Xavfsizlik qoidalari

- `/etc/zakovat-backup.env` va restic parol fayli: `chmod 600`, egasi root. Chatga yoki xabarga yozilmaydi.
- **Restic paroli parol menejerida ham saqlanadi.** Parol yo'qolsa, birorta backup ochilmaydi.
- B2 kaliti faqat bitta bucket'ga ruxsatli bo'ladi.
- Skriptlar production bazasiga faqat o'qish uchun ulanadi. Restore test production bazasiga tegmaydi.

## Qo'lda tiklash (favqulodda holat)

```
source /etc/zakovat-backup.env        # restic sozlamalari
restic snapshots --tag zakovat        # nusxalar ro'yxati
restic restore <ID> --target /root/restore
# /root/restore/var/backups/zakovat/staging/zakovat.dump — shu fayldan tiklanadi.
```

Production bazasini dump'dan qayta tiklash ma'lumotni almashtiradi — buni faqat aniq qaror va
yangi backup'dan keyin, bosqichma-bosqich bajaring.

## Ma'lum cheklov

Nazorat sonlari dump'dan bir lahza oldin olinadi. Agar shu oraliqda kimdir yozuv kiritsa, restore test
farqni ko'rsatadi (ma'lumot yo'qolmaydi, faqat ogohlantirish chiqadi). Shuning uchun backup tungi soatda.
