#!/usr/bin/env bash
# systemd xizmati umuman ishga tushmasa yoki to'xtab qolsa (skript ichidagi tutqichdan tashqari holatlar),
# shu skript Telegram orqali xabar beradi. $1 = xizmat nomi.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
source "$HERE/lib.sh"
set +e
SERVICE="${1:-zakovat-backup.service}"
alert "❌ Zakovat: «${SERVICE}» xizmati muvaffaqiyatsiz tugadi. Tekshirish: journalctl -u ${SERVICE} -n 100"
