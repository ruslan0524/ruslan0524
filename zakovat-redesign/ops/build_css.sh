#!/usr/bin/env bash
# Tailwind CSS'ni qayta yig'adi (faqat shablon/klasslar o'zgarganda, dasturchi kompyuterida). Natija git'ga qo'shiladi.
set -euo pipefail
cd "$(dirname "$0")/.."
npx --yes tailwindcss@3.4.17 -c ops/tw/tailwind.config.js -i ops/tw/input.css -o core/static/core/tw.css --minify
ls -l core/static/core/tw.css
