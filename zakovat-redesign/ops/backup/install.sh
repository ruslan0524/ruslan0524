#!/usr/bin/env bash
# Zakovat backup tizimini serverga o'rnatish. Har bir buyruq alohida, tasdiq bilan bajariladi:
#
#   sudo ops/backup/install.sh setup          # restic + systemd fayllari + sozlama shabloni (timer YOQILMAYDI)
#   sudo ops/backup/install.sh init-repo      # bulutda shifrlangan restic omborini yaratish (bir marta)
#   sudo ops/backup/install.sh run-backup     # birinchi backup'ni qo'lda ishga tushirish
#   sudo ops/backup/install.sh run-restore    # restore testini qo'lda ishga tushirish
#   sudo ops/backup/install.sh enable-timers  # kunlik backup va oylik restore testini yoqish
#   sudo ops/backup/install.sh status         # holat
#
# Production bazasiga hech narsa yozmaydi. Mavjud /etc/zakovat-backup.env ni hech qachon ustidan yozmaydi.

set -Eeuo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ZAKOVAT_DIR="$(cd "$HERE/../.." && pwd)"
ENV_FILE=/etc/zakovat-backup.env
RESTIC_VERSION=0.17.3
RESTIC_SHA256=5097faeda6aa13167aae6e36efdba636637f8741fed89bbf015678334632d4d3  # restic_0.17.3_linux_amd64.bz2

[[ $EUID -eq 0 ]] || { echo "root sifatida ishga tushiring."; exit 1; }

install_restic() {
  if command -v restic >/dev/null; then echo "restic bor: $(restic version)"; return; fi
  if apt-get install -y restic >/dev/null 2>&1 && command -v restic >/dev/null; then
    echo "restic apt orqali o'rnatildi: $(restic version)"; return
  fi
  echo "apt'da restic yo'q — rasmiy GitHub relizi yuklanadi va SHA-256 tekshiriladi."
  local tmp; tmp="$(mktemp -d)"
  curl -fsSL -o "$tmp/restic.bz2" \
    "https://github.com/restic/restic/releases/download/v${RESTIC_VERSION}/restic_${RESTIC_VERSION}_linux_amd64.bz2"
  echo "${RESTIC_SHA256}  $tmp/restic.bz2" | sha256sum -c --quiet
  bunzip2 "$tmp/restic.bz2"
  install -m 755 "$tmp/restic" /usr/local/bin/restic
  rm -rf "$tmp"
  echo "restic o'rnatildi: $(restic version)"
}

require_env() {
  [[ -f "$ENV_FILE" ]] || { echo "$ENV_FILE yo'q. Avval: install.sh setup"; exit 1; }
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
  local missing=()
  for v in RESTIC_REPOSITORY RESTIC_PASSWORD_FILE ALERT_CHAT_ID; do [[ -n "${!v:-}" ]] || missing+=("$v"); done
  if [[ "${RESTIC_REPOSITORY:-}" == b2:* ]]; then
    for v in B2_ACCOUNT_ID B2_ACCOUNT_KEY; do [[ -n "${!v:-}" ]] || missing+=("$v"); done
  elif [[ -n "${RESTIC_REPOSITORY:-}" && "${RESTIC_REPOSITORY}" != /* ]]; then
    # Nisbiy yo'l (masalan "zakovat-backup") ombor joriy papkada yaratilishiga olib keladi.
    echo "RESTIC_REPOSITORY noto'g'ri: '${RESTIC_REPOSITORY}'. To'g'ri ko'rinish: b2:BUCKET_NOMI:server"; exit 1
  fi
  if (( ${#missing[@]} )); then echo "$ENV_FILE da to'ldirilmagan: ${missing[*]}"; exit 1; fi
  [[ -s "$RESTIC_PASSWORD_FILE" ]] || { echo "Restic parol fayli bo'sh yoki yo'q: $RESTIC_PASSWORD_FILE"; exit 1; }
  if [[ "$(stat -c %a "$ENV_FILE")" != "600" || "$(stat -c %a "$RESTIC_PASSWORD_FILE")" != "600" ]]; then
    echo "Ruxsatlar 600 bo'lishi kerak: chmod 600 $ENV_FILE $RESTIC_PASSWORD_FILE"; exit 1
  fi
}

case "${1:-}" in
  setup)
    install_restic
    if [[ -f "$ENV_FILE" ]]; then
      echo "$ENV_FILE allaqachon bor — o'zgartirilmadi."
    else
      install -m 600 "$HERE/zakovat-backup.env.example" "$ENV_FILE"
      echo "Shablon yaratildi: $ENV_FILE (chmod 600). Uni to'ldiring."
    fi
    for unit in "$HERE"/systemd/*; do
      sed "s|@ZAKOVAT_DIR@|${ZAKOVAT_DIR}|g" "$unit" > "/etc/systemd/system/$(basename "$unit")"
    done
    chmod +x "$HERE"/*.sh
    systemctl daemon-reload
    echo "systemd fayllari o'rnatildi. Timer'lar hali YOQILMAGAN."
    ;;
  init-repo)
    require_env
    if restic cat config >/dev/null 2>&1; then
      echo "Restic ombori allaqachon mavjud — qayta yaratilmadi."
    else
      restic init
      echo "Shifrlangan ombor yaratildi. Parol nusxasi parol menejeringizda ekanini yana bir bor tekshiring."
    fi
    ;;
  run-backup)
    require_env
    rc=0; systemctl start zakovat-backup.service || rc=$?
    journalctl -u zakovat-backup.service -n 25 --no-pager
    if (( rc != 0 )); then echo "XATO: zakovat-backup.service muvaffaqiyatsiz tugadi."; exit "$rc"; fi
    echo "Muvaffaqiyatli."
    ;;
  run-restore)
    require_env
    rc=0; systemctl start zakovat-restore-test.service || rc=$?
    journalctl -u zakovat-restore-test.service -n 25 --no-pager
    if (( rc != 0 )); then echo "XATO: zakovat-restore-test.service muvaffaqiyatsiz tugadi."; exit "$rc"; fi
    echo "Muvaffaqiyatli."
    ;;
  enable-timers)
    require_env
    systemctl enable --now zakovat-backup.timer zakovat-restore-test.timer
    systemctl list-timers 'zakovat-*' --no-pager
    ;;
  status)
    systemctl list-timers 'zakovat-*' --no-pager || true
    systemctl status zakovat-backup.service --no-pager -n 5 || true
    if [[ -f "$ENV_FILE" ]]; then
      require_env
      restic snapshots --tag zakovat --compact || true
    fi
    ;;
  *)
    sed -n '2,12p' "$0"; exit 1
    ;;
esac
