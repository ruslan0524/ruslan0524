# Bepul joylash: Supabase (baza) + Render (API + bot)

## 1. Supabase — baza
1. supabase.com → New project (nom: xarajat, region: Frankfurt/yaqin, **baza parolini saqlang**).
2. Project → **Connect** → **Session pooler** (yoki Transaction pooler) manzilini nusxalang:
   `postgresql://postgres.xxxx:[PAROL]@aws-0-....pooler.supabase.com:5432/postgres`
   `[PAROL]` o'rniga o'z parolingizni qo'ying. (Direct connection IPv6 — Render'da ishlamasligi mumkin, pooler ishlatilsin.)
3. Jadvallar server birinchi ishga tushganda o'zi yaratiladi.

## 2. Render — servis
1. GitHub repo (`ruslan0524/ruslan0524`) → render.com → New → **Blueprint** (yoki Web Service → Docker).
   Root directory: `xarajat-tracker/backend`, branch: ishlayotgan branch.
2. Maxfiy sozlamalar (Environment):
   - `DATABASE_URL` = Supabase manzili (yuqoridagi)
   - `BOT_TOKEN` = BotFather tokeni (faqat Render sozlamasiga!)
   - `PUBLIC_URL` = Render bergan manzil, masalan `https://xarajat-api.onrender.com` (servis yaratilgach qo'shiladi, keyin Redeploy)
   - `JWT_SECRET`, `WEBHOOK_SECRET` avtomatik yaratiladi.
3. Deploy tugagach: `https://<nom>.onrender.com/health` → `{"status":"ok"}`.

## 3. Eski bot bilan to'qnashmasligi uchun
Kompyuterdagi bot (`python -m app.bot.main`) va API oynalarini **to'xtating** — webhook va polling bir vaqtda ishlamaydi.

## 4. Ilova
Ilovada server manzili: `https://<nom>.onrender.com` → botda `/link` → kod.
(Baza yangi, shuning uchun eski ma'lumotlar ko'chmaydi; yangidan boshlanadi.)

## Eslatma
Bepul Render 15 daqiqa so'rovsiz uxlaydi; birinchi so'rov ~30–60 soniya oladi (ilovada sinxron uzoqroq kutadi, bot javobi ham kechikadi).
