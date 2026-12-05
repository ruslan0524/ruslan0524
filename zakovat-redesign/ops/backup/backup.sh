#!/usr/bin/env bash
# Kunlik backup:
#   1) nazorat sonlari  2) pg_dump (-Fc)  3) dump o'qilishini tekshirish
#   4) konfiguratsiya + SHA-256  5) restic: shifrlab bulutga  6) 30 kunlik tarix  7) hisobot
# Har qanday xato — darhol Telegram ogohlantirishi va nol bo'lmagan chiqish kodi.
# Production bazasiga faqat O'QISH uchun ulanadi.

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
source "$HERE/lib.sh"

STEP="boshlanish"
START_TS=$(date +%s)
on_error() {
  local code=$?
  alert "❌ Zakovat BACKUP XATO — «${STEP}» bosqichida (kod ${code}). Batafsil: journalctl -u zakovat-backup -n 100"
  exit "$code"
}
trap on_error ERR

mkdir -p "$BACKUP_DIR/staging" "$BACKUP_DIR/local"
chmod 700 "$BACKUP_DIR"

STEP="qulf"
exec 9>"$BACKUP_DIR/.lock"
if ! flock -n 9; then
  alert "⚠️ Zakovat backup: oldingi backup hali tugamagan, bu safar o'tkazib yuborildi."
  exit 1
fi

STAMP="$(date +%Y%m%d-%H%M%S)"
STAGE="$BACKUP_DIR/staging"
rm -rf "${STAGE:?}"/*
mkdir -p "$STAGE/config"

STEP="nazorat sonlari"
control_counts > "$STAGE/counts.txt"
[[ -s "$STAGE/counts.txt" ]]

STEP="pg_dump"
pg_exec pg_dump -U "$PG_USER" -d "$PG_DB" -Fc --no-owner > "$STAGE/zakovat.dump"

STEP="dump tekshiruvi"
DUMP_BYTES=$(stat -c %s "$STAGE/zakovat.dump")
if (( DUMP_BYTES < 1024 )); then
  log "Dump juda kichik: ${DUMP_BYTES} bayt"; false
fi
pg_exec pg_restore --list < "$STAGE/zakovat.dump" > "$STAGE/toc.txt"
for table in core_student core_enrollment core_payment core_attendance core_testresult core_user; do
  if ! grep -q "TABLE DATA public ${table} " "$STAGE/toc.txt"; then
    log "Dump ichida ${table} jadvali ma'lumoti yo'q"; false
  fi
done

STEP="konfiguratsiya"
for f in docker-compose.yml Caddyfile; do
  if [[ -f "$ZAKOVAT_DIR/$f" ]]; then
    cp "$ZAKOVAT_DIR/$f" "$STAGE/config/$f"
  fi
done
printf 'stamp=%s\nhost=%s\n' "$STAMP" "$(hostname)" > "$STAGE/meta.txt"
SUMS_TMP="$(mktemp)"
(cd "$STAGE" && find . -type f ! -name SHA256SUMS ! -name toc.txt -print0 | sort -z | xargs -0 sha256sum > "$SUMS_TMP")
mv "$SUMS_TMP" "$STAGE/SHA256SUMS"

STEP="lokal nusxa"
cp "$STAGE/zakovat.dump" "$BACKUP_DIR/local/zakovat-$STAMP.dump"
find "$BACKUP_DIR/local" -name 'zakovat-*.dump' -mtime +"$KEEP_LOCAL_DAYS" -delete

STEP="restic backup"
restic backup --quiet --tag "$RESTIC_TAG" --host "$RESTIC_HOST" "$STAGE"

STEP="restic tarix (${KEEP_DAILY} kun)"
restic forget --quiet --tag "$RESTIC_TAG" --group-by host,tags --keep-daily "$KEEP_DAILY" --prune

if [[ "$(date +%u)" == "7" || "${FORCE_CHECK:-0}" == "1" ]]; then
  STEP="restic check (haftalik)"
  restic check --quiet
fi

STEP="hisobot"
SNAPSHOTS=$(restic snapshots --quiet --tag "$RESTIC_TAG" --json | python3 -c 'import json,sys; print(len(json.load(sys.stdin)))')
ELAPSED=$(( $(date +%s) - START_TS ))
alert "✅ Zakovat backup tayyor (${STAMP})
Hajm: $(human_size "$DUMP_BYTES"), vaqt: ${ELAPSED} s
O'quvchilar: $(count_value "$STAGE/counts.txt" students), to'lovlar: $(count_value "$STAGE/counts.txt" payments)
Bulutdagi nusxalar: ${SNAPSHOTS}"
log "Backup muvaffaqiyatli: $STAMP"
