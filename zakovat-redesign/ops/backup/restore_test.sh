#!/usr/bin/env bash
# Restore testi: bulutdagi eng so'nggi nusxani tiklab, ishlashini isbotlaydi.
#   1) restic restore (shifrni ochish)  2) SHA-256 tekshiruvi
#   3) VAQTINCHALIK bazaga pg_restore   4) nazorat sonlari backup paytidagisi bilan solishtiriladi
# Production bazasiga TEGMAYDI: serverda tarmoqsiz alohida postgres:16 konteyner ishlatiladi
# va test oxirida o'chiriladi.

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
source "$HERE/lib.sh"

STEP="boshlanish"
START_TS=$(date +%s)
CONTAINER="zakovat-restore-test-$$"
TEMP_DB="${RESTORE_TEMP_DB:-zakovat_restore_test}"
WORK="$(mktemp -d "${RESTORE_WORK_ROOT:-/var/tmp}/zakovat-restore.XXXXXX")"

cleanup() {
  if [[ "$RESTORE_MODE" == "docker" ]]; then
    docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
  else
    dropdb -U "$PG_USER" --if-exists "$TEMP_DB" >/dev/null 2>&1 || true
  fi
  rm -rf "$WORK"
}
trap cleanup EXIT

on_error() {
  local code=$?
  alert "❌ Zakovat RESTORE TEST XATO — «${STEP}» bosqichida (kod ${code}). Backup'dan tiklash ishlamasligi mumkin, darhol tekshiring."
  exit "$code"
}
trap on_error ERR

if [[ "$RESTORE_MODE" != "docker" && "$TEMP_DB" == "$PG_DB" ]]; then
  log "Xavfsizlik: vaqtinchalik baza nomi production bilan bir xil bo'lmasligi kerak."; exit 2
fi

STEP="restic restore"
restic restore latest --quiet --tag "$RESTIC_TAG" --host "$RESTIC_HOST" --target "$WORK"
DUMP="$(find "$WORK" -name zakovat.dump -print -quit)"
[[ -n "$DUMP" ]]
DIR="$(dirname "$DUMP")"
STAMP="$(grep '^stamp=' "$DIR/meta.txt" | cut -d= -f2)"

STEP="SHA-256 tekshiruvi"
(cd "$DIR" && sha256sum --quiet -c SHA256SUMS)

STEP="vaqtinchalik baza"
if [[ "$RESTORE_MODE" == "docker" ]]; then
  PASS="$(head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n')"
  docker run -d --name "$CONTAINER" --network none \
    -e POSTGRES_USER="$PG_USER" -e POSTGRES_DB="$TEMP_DB" -e POSTGRES_PASSWORD="$PASS" \
    postgres:16 >/dev/null
  # Ishga tushirish paytida server faqat socket'da tinglaydi; TCP javob bersa — tayyor.
  for _ in $(seq 1 90); do
    if docker exec "$CONTAINER" pg_isready -q -h 127.0.0.1 -U "$PG_USER" -d "$TEMP_DB"; then break; fi
    sleep 1
  done
  docker exec "$CONTAINER" pg_isready -q -h 127.0.0.1 -U "$PG_USER" -d "$TEMP_DB"
  temp_exec() { docker exec -i "$CONTAINER" "$@"; }
else
  dropdb -U "$PG_USER" --if-exists "$TEMP_DB"
  createdb -U "$PG_USER" "$TEMP_DB"
  temp_exec() { "$@"; }
fi

STEP="pg_restore"
temp_exec pg_restore -U "$PG_USER" -d "$TEMP_DB" --no-owner --exit-on-error < "$DUMP"

STEP="nazorat sonlari"
temp_exec psql -X -v ON_ERROR_STOP=1 -U "$PG_USER" -d "$TEMP_DB" -At -c "$CONTROL_SQL" > "$WORK/restored_counts.txt"

STEP="solishtirish"
if ! diff <(sort "$DIR/counts.txt") <(sort "$WORK/restored_counts.txt") > "$WORK/diff.txt"; then
  alert "❌ Zakovat RESTORE TEST: tiklangan baza backup paytidagi sonlarga mos emas (${STAMP}).
$(head -20 "$WORK/diff.txt")"
  exit 3
fi

ELAPSED=$(( $(date +%s) - START_TS ))
alert "✅ Zakovat restore test muvaffaqiyatli (nusxa ${STAMP}, ${ELAPSED} s)
O'quvchilar: $(count_value "$WORK/restored_counts.txt" students), yozilishlar: $(count_value "$WORK/restored_counts.txt" enrollments)
To'lovlar: $(count_value "$WORK/restored_counts.txt" payments) ta, jami $(count_value "$WORK/restored_counts.txt" payments_valid_sum)
Davomat: $(count_value "$WORK/restored_counts.txt" attendance), test natijalari: $(count_value "$WORK/restored_counts.txt" test_results)"
log "Restore test muvaffaqiyatli: $STAMP"
