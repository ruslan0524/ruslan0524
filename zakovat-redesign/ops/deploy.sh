#!/usr/bin/env bash
# Zakovat deploy — yagona nazorat qilinadigan yo'l. Har xavfli qadamdan oldin «ha» so'raydi.
#
#   1) holat     2) yangi backup (bulut + tekshiruv)     3) eski image'ni qaytarish uchun teglash
#   4) build     5) migratsiya rejasi -> TASDIQ -> migrate     6) web va bot'ni qayta ishga tushirish
#   7) tekshiruv: migrate --check, konteynerlar, nazorat sonlari
#
# Oldin: yangi kod /root/zakovat ga ko'chirilgan va ops/staging_check.sh muvaffaqiyatli o'tgan bo'lishi kerak.
#   bash /root/zakovat/ops/deploy.sh

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=backup/lib.sh
source "$HERE/backup/lib.sh"
cd "$ZAKOVAT_DIR"

STAMP="$(date +%Y%m%d-%H%M%S)"
STEP="boshlanish"
ROLLBACK_HINT=""

on_error() {
  local code=$?
  log "XATO: «${STEP}» bosqichida (kod ${code})."
  [[ -n "$ROLLBACK_HINT" ]] && printf '\nQaytarish yo'"'"'li:\n%s\n' "$ROLLBACK_HINT"
  alert "❌ Zakovat DEPLOY to'xtadi — «${STEP}» bosqichida. Serverdagi ko'rsatmaga qarang."
  exit "$code"
}
trap on_error ERR

confirm() {
  local answer
  read -r -p "$1 Davom etamizmi? [ha/yo'q]: " answer
  if [[ "$answer" != "ha" ]]; then
    log "To'xtatildi. Production bazasi va ishlab turgan tizim o'zgartirilmadi."; trap - ERR; exit 1
  fi
}

STEP="holat"
docker compose ps
confirm "Hozirgi holat yuqorida."

STEP="backup"
log "Yangi backup olinmoqda (bulutga, tekshiruv bilan)..."
systemctl start zakovat-backup.service
control_counts > "$BACKUP_DIR/deploy-$STAMP-before.txt"
log "Backup tayyor. Nazorat sonlari: $BACKUP_DIR/deploy-$STAMP-before.txt"

STEP="qaytarish uchun teg"
for svc in web bot; do
  id="$(docker inspect --format '{{.Image}}' "$(docker compose ps -q "$svc")")"
  docker tag "$id" "zakovat-rollback-$svc:$STAMP"
done
ROLLBACK_HINT="  1) Migratsiyani qaytarish (yangi image bilan, kerak bo'lsa):
       docker compose run --rm --no-deps web python manage.py migrate core <oldingi_raqam>
  2) Eski image'ga qaytish:
       docker tag zakovat-rollback-web:$STAMP zakovat-web:latest
       docker tag zakovat-rollback-bot:$STAMP zakovat-bot:latest
       docker compose up -d --no-build web bot
  3) Eng yomon holatda: $BACKUP_DIR/local/ dagi deploy oldidan olingan dump'dan tiklash (men bilan birga)."
log "Eski image'lar teglandi: zakovat-rollback-web:$STAMP, zakovat-rollback-bot:$STAMP"

STEP="build"
docker compose build web bot

STEP="migratsiya rejasi"
docker compose run --rm --no-deps web python manage.py migrate --plan
confirm "Yuqoridagi migratsiyalar PRODUCTION bazasida bajariladi."

STEP="migratsiya"
docker compose run --rm --no-deps web python manage.py migrate --noinput

STEP="qayta ishga tushirish"
docker compose up -d --no-build web bot
sleep 8

STEP="tekshiruv"
docker compose ps
docker compose exec -T web python manage.py migrate --check
control_counts > "$BACKUP_DIR/deploy-$STAMP-after.txt"
if diff "$BACKUP_DIR/deploy-$STAMP-before.txt" "$BACKUP_DIR/deploy-$STAMP-after.txt"; then
  log "Nazorat sonlari deploy oldidan va keyin bir xil."
else
  log "DIQQAT: sonlar farq qiladi. Deploy paytida kimdir ma'lumot kiritgan bo'lishi mumkin — tekshiramiz."
fi

trap - ERR
alert "✅ Zakovat deploy tugadi (${STAMP}). Qaytarish uchun teglar: zakovat-rollback-*:${STAMP}" || true
log "Deploy tugadi. Endi panel va botni qo'lda tekshiring."
