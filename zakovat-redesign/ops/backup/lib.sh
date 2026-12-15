#!/usr/bin/env bash
# Zakovat backup tizimi: umumiy sozlamalar va funksiyalar.
# Bu fayl to'g'ridan-to'g'ri ishga tushirilmaydi — backup.sh va restore_test.sh uni o'qiydi.
#
# Sozlamalar /etc/zakovat-backup.env faylidan olinadi (faqat root o'qiydi, chmod 600).
# Sirlar (B2 kaliti, restic paroli) hech qachon logga yoki Telegram xabariga yozilmaydi.

set -Eeuo pipefail
umask 077

ENV_FILE="${ZAKOVAT_BACKUP_ENV:-/etc/zakovat-backup.env}"
if [[ -f "$ENV_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi

: "${ZAKOVAT_DIR:=/root/zakovat}"          # loyiha papkasi (docker-compose.yml shu yerda)
: "${BACKUP_DIR:=/var/backups/zakovat}"    # serverdagi vaqtinchalik va lokal nusxalar
: "${KEEP_LOCAL_DAYS:=3}"                  # serverda saqlanadigan lokal dump'lar (kun)
: "${KEEP_DAILY:=30}"                      # bulutdagi kunlik tarix (kun)
: "${PG_DB:=zakovat}"
: "${PG_USER:=zakovat}"
: "${PG_MODE:=docker}"                     # docker = serverdagi `db` konteyneri; local = sinov uchun
: "${RESTORE_MODE:=docker}"                # docker = vaqtinchalik postgres:16 konteyner; local = sinov
: "${RESTIC_TAG:=zakovat}"
: "${RESTIC_HOST:=zakovat-server}"
# systemd xizmatlarida $HOME yo'q: restic keshi uchun aniq papka (bulutga so'rovlar kamayadi).
: "${RESTIC_CACHE_DIR:=/var/cache/zakovat-restic}"
export RESTIC_CACHE_DIR

log() { printf '%s %s\n' "$(date '+%F %T')" "$*"; }

# Postgres buyrug'ini production bazasi yonida bajaradi.
pg_exec() {
  if [[ "$PG_MODE" == "docker" ]]; then
    (cd "$ZAKOVAT_DIR" && docker compose exec -T db "$@")
  else
    "$@"
  fi
}

# .env dan bitta qiymatni o'qiydi (masalan BOT_TOKEN). Qiymat logga chiqmaydi.
read_env_var() {
  local file="$ZAKOVAT_DIR/.env"
  [[ -f "$file" ]] || return 0
  grep -E "^${1}=" "$file" | tail -1 | cut -d= -f2- | tr -d '\r' | sed -e 's/^"//' -e 's/"$//'
}

# Telegram orqali ogohlantirish. ALERT_DRY_RUN=1 bo'lsa faqat logga yozadi (sinov uchun).
alert() {
  local text="$1"
  log "XABAR: $text"
  if [[ "${ALERT_DRY_RUN:-0}" == "1" ]]; then
    printf '%s\n' "$text" >> "${ALERT_LOG:-/dev/null}"
    return 0
  fi
  local token="${ALERT_BOT_TOKEN:-}"
  [[ -n "$token" ]] || token="$(read_env_var BOT_TOKEN)"
  if [[ -z "$token" || -z "${ALERT_CHAT_ID:-}" ]]; then
    log "Ogohlantirish yuborilmadi: ALERT_CHAT_ID yoki bot tokeni yo'q."
    return 1
  fi
  local chat
  for chat in ${ALERT_CHAT_ID//,/ }; do
    # Token URL ichida: curl konfiguratsiyasi stdin orqali beriladi, jarayonlar ro'yxatida ko'rinmaydi.
    if ! curl -fsS --max-time 20 -K - \
          --data-urlencode "chat_id=${chat}" --data-urlencode "text=${text}" >/dev/null <<<"url = \"https://api.telegram.org/bot${token}/sendMessage\""; then
      log "Telegram xabari yuborilmadi (chat ${chat})."
    fi
  done
}

# Nazorat sonlari: backup va tiklashdan keyin solishtiriladi. Natija: "nom|qiymat" qatorlari.
CONTROL_SQL="
SELECT 'students',          count(*)::text FROM core_student
UNION ALL SELECT 'enrollments',    count(*)::text FROM core_enrollment
UNION ALL SELECT 'payments',       count(*)::text FROM core_payment
UNION ALL SELECT 'payments_valid_sum', coalesce(sum(amount), 0)::text FROM core_payment WHERE cancelled_at IS NULL
UNION ALL SELECT 'lessons',        count(*)::text FROM core_lesson
UNION ALL SELECT 'attendance',     count(*)::text FROM core_attendance
UNION ALL SELECT 'test_results',   count(*)::text FROM core_testresult
UNION ALL SELECT 'users',          count(*)::text FROM core_user
UNION ALL SELECT 'expenses',       count(*)::text FROM core_expense;
"

control_counts() {  # production bazasi
  pg_exec psql -X -v ON_ERROR_STOP=1 -U "$PG_USER" -d "$PG_DB" -At -c "$CONTROL_SQL"
}

count_value() {  # $1 = fayl, $2 = nom
  grep -E "^${2}\|" "$1" | cut -d'|' -f2
}

human_size() { numfmt --to=iec --suffix=B "$1" 2>/dev/null || echo "${1}B"; }
