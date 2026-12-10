#!/usr/bin/env bash
# bgm.mp3 + (ixtiyoriy) voiceover.mp3 + SFX  ->  assets/audio/mix.m4a (45 s)
set -euo pipefail
cd "$(dirname "$0")/../assets/audio"
[ -f bgm.mp3 ] && [ -f sfx/shutter.wav ] || python3 ../../tools/make_audio.py
IN=(-i bgm.mp3 -i sfx/whoosh.wav -i sfx/pop.wav -i sfx/shutter.wav -i sfx/ding.wav)
F="[0:a]atrim=0:45,volume=0.8[bg]"
VO=""
if [ -f voiceover.mp3 ]; then
  IN+=(-i voiceover.mp3)
  F="[5:a]asplit[vo][vk];[0:a]atrim=0:45,volume=0.9[b0];[b0][vk]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[bg]"; VO="[vo]volume=1.4[vv];"
fi
F="$F;${VO}[1:a]asplit=4[w1][w2][w3][w4];[w1]adelay=7300|7300[a1];[w2]adelay=16300|16300[a2];[w3]adelay=25300|25300[a3];[w4]adelay=34300|34300[a4];\
[2:a]adelay=3900|3900,volume=1.2[a5];[3:a]adelay=11900|11900,volume=1.3[a6];[4:a]adelay=40500|40500[a7]"
MIX="[bg][a1][a2][a3][a4][a5][a6][a7]"; N=8
[ -n "$VO" ] && MIX="$MIX[vv]" && N=9
F="$F;${MIX}amix=inputs=$N:duration=first:normalize=0,alimiter=limit=0.95[out]"
ffmpeg -y -loglevel error "${IN[@]}" -filter_complex "$F" -map "[out]" -t 45 -c:a aac -b:a 192k mix.m4a
echo "tayyor: assets/audio/mix.m4a"
