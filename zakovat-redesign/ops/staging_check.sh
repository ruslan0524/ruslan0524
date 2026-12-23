#!/usr/bin/env bash
# Staging tekshiruvi: yangi versiyani PRODUCTION NUSXASIDA sinaydi. Production bazasi, kodi va konteynerlariga tegmaydi.
#
#   1) yangi kod ALOHIDA papkada turadi (standart: /root/zakovat-staging), production papkasi bo'lsa — rad etiladi
#   2) eng so'nggi backup dump'i tarmoqsiz vaqtinchalik postgres:16 konteynerga tiklanadi
#   3) "oldin" qarzlar surati — HOZIR ISHLAYOTGAN (eski) image bilan
#   4) yangi image alohida teg bilan build qilinadi: zakovat-staging:<vaqt> (production image'lari o'zgarmaydi)
#   5) yangi migratsiyalar faqat nusxada bajariladi; "keyin" surati, solishtirish va hisobotlar
#   6) natija /var/backups/zakovat/staging-<vaqt>/ ga yoziladi; vaqtinchalik konteyner va tarmoq o'chiriladi
#
# Ishga tushirish (yangi kod /root/zakovat-staging ga ochilgandan keyin):
#   bash /root/zakovat-staging/ops/staging_check.sh
# Yangi qoidalar oyini sinash: BILLING_V2_FROM=2027-01 bash /root/zakovat-staging/ops/staging_check.sh

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$(cd "$HERE/.." && pwd)"
# shellcheck source=backup/lib.sh
source "$HERE/backup/lib.sh"

STAMP="$(date +%Y%m%d-%H%M%S)"
TODAY="$(TZ=Asia/Tashkent date +%F)"
OUT="$BACKUP_DIR/staging-$STAMP"
NET="zakovat-staging-$$"
DB="zakovat-staging-db-$$"
NEW_IMAGE="zakovat-staging:$STAMP"
PASS="$(head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n')"
STEP="boshlanish"

cleanup() {
  docker rm -f "$DB" >/dev/null 2>&1 || true
  docker network rm "$NET" >/dev/null 2>&1 || true
}
trap cleanup EXIT
trap 'log "XATO: «${STEP}» bosqichida. Production o'"'"'zgarmadi."; exit 1' ERR

STEP="papkalar"
PROD="$(cd "$ZAKOVAT_DIR" && pwd -P)"
if [[ "$(cd "$SRC" && pwd -P)" == "$PROD" ]]; then
  log "RAD ETILDI: yangi kod production papkasida ($PROD). Uni alohida papkaga oching, masalan /root/zakovat-staging."
  exit 1
fi
[[ -f "$SRC/manage.py" && -f "$SRC/Dockerfile" ]]
mkdir -p "$OUT"
chmod 700 "$OUT"
log "Yangi kod: $SRC  |  Production: $PROD  |  Natija: $OUT"

STEP="eng so'nggi dump"
DUMP="$(find "$BACKUP_DIR/local" -name 'zakovat-*.dump' -printf '%T@ %p\n' | sort -n | tail -1 | cut -d' ' -f2-)"
[[ -n "$DUMP" ]]
log "Dump: $DUMP"

STEP="eski image"
OLD_IMAGE="$(cd "$PROD" && docker inspect --format '{{.Image}}' "$(docker compose ps -q web)")"
[[ -n "$OLD_IMAGE" ]]
log "Hozir ishlayotgan image: ${OLD_IMAGE:0:19}"

STEP="vaqtinchalik baza"
docker network create --internal "$NET" >/dev/null
docker run -d --name "$DB" --network "$NET" --network-alias staging-db \
  -e POSTGRES_USER="$PG_USER" -e POSTGRES_DB="$PG_DB" -e POSTGRES_PASSWORD="$PASS" postgres:16 >/dev/null
for _ in $(seq 1 90); do
  if docker exec "$DB" pg_isready -q -h 127.0.0.1 -U "$PG_USER" -d "$PG_DB"; then break; fi
  sleep 1
done
docker exec "$DB" pg_isready -q -h 127.0.0.1 -U "$PG_USER" -d "$PG_DB"
docker exec -i "$DB" pg_restore -U "$PG_USER" -d "$PG_DB" --no-owner --exit-on-error < "$DUMP"
docker exec -i "$DB" psql -X -v ON_ERROR_STOP=1 -U "$PG_USER" -d "$PG_DB" -At -c "$CONTROL_SQL" > "$OUT/counts_before.txt"

WORK="$OUT/work"
mkdir -p "$WORK"
cp "$SRC/core/management/commands/debt_snapshot.py" "$WORK/"

# Fayllar konteynerga stdin (tar) orqali beriladi, natija stdout orqali olinadi — bind mount ishlatilmaydi.
app() {  # $1 = image, qolganlari = buyruq. Faqat vaqtinchalik bazaga ulanadi, tashqi tarmoq yo'q.
  local image="$1"; shift
  tar -C "$WORK" -cf - . | docker run --rm -i --network "$NET" \
    -e POSTGRES_HOST=staging-db -e POSTGRES_DB="$PG_DB" -e POSTGRES_USER="$PG_USER" -e POSTGRES_PASSWORD="$PASS" \
    -e DJANGO_SECRET_KEY=staging-only -e DJANGO_DEBUG=0 -e BOT_TOKEN= \
    -e BILLING_ENGINE="${BILLING_ENGINE:-v2}" -e BILLING_V2_FROM="${BILLING_V2_FROM:-}" \
    "$image" sh -c 'mkdir -p /tmp/work && tar -xf - -C /tmp/work && cp /tmp/work/debt_snapshot.py core/management/commands/debt_snapshot.py && exec "$@"' sh "$@"
}

STEP="oldingi surat (eski kod)"
app "$OLD_IMAGE" python manage.py debt_snapshot --out - --today "$TODAY" > "$WORK/before.csv"
app "$OLD_IMAGE" python manage.py debt_snapshot --overpayments --today "$TODAY" > "$OUT/overpayments_before.txt"

STEP="yangi image build ($NEW_IMAGE)"
docker build -q -t "$NEW_IMAGE" "$SRC" >/dev/null

STEP="migratsiya rejasi (nusxada)"
app "$NEW_IMAGE" python manage.py migrate --plan | tee "$OUT/migrate_plan.txt"

STEP="migratsiya (faqat nusxada)"
app "$NEW_IMAGE" python manage.py migrate --noinput | tee "$OUT/migrate.txt"

STEP="keyingi surat (yangi kod)"
app "$NEW_IMAGE" python manage.py debt_snapshot --out - --today "$TODAY" > "$WORK/after.csv"
docker exec -i "$DB" psql -X -v ON_ERROR_STOP=1 -U "$PG_USER" -d "$PG_DB" -At -c "$CONTROL_SQL" > "$OUT/counts_after.txt"

STEP="solishtirish va hisobotlar"
app "$NEW_IMAGE" python manage.py debt_snapshot --compare /tmp/work/before.csv /tmp/work/after.csv > "$OUT/compare.txt"
report() {  # $1 = fayl nomi, qolganlari = buyruq. Bu versiyada buyruq bo'lmasa — shuni yozadi, to'xtamaydi.
  local name="$1"; shift
  app "$NEW_IMAGE" python manage.py "$@" > "$OUT/$name.txt" 2>&1 || echo "(bu versiyada mavjud emas yoki xato)" >> "$OUT/$name.txt"
}
app "$NEW_IMAGE" python manage.py debt_snapshot --overpayments --today "$TODAY" > "$OUT/overpayments.txt"
app "$NEW_IMAGE" python manage.py debt_snapshot --duration-exceeded --today "$TODAY" > "$OUT/duration_exceeded.txt"
report left_without_date report_left_without_date
report legacy_discounts convert_legacy_discounts
report close_months_plan close_months --previous
report check_deploy check --deploy --fail-level ERROR

echo
head -n 8 "$OUT/compare.txt"
for f in overpayments duration_exceeded left_without_date legacy_discounts close_months_plan; do
  printf '%-20s %s\n' "$f:" "$(tail -n 1 "$OUT/$f.txt")"
done
echo
if diff "$OUT/counts_before.txt" "$OUT/counts_after.txt" > "$OUT/counts_diff.txt"; then
  log "Nazorat sonlari: migratsiyadan oldin va keyin BIR XIL (hech narsa o'chmadi)."
else
  log "DIQQAT: nazorat sonlari farq qiladi:"; cat "$OUT/counts_diff.txt"; exit 2
fi
log "Natijalar: $OUT. Staging image: $NEW_IMAGE (production'da ishlatilmaydi)."
