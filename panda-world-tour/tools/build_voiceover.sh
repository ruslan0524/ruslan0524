#!/usr/bin/env bash
# assets/audio/vo/s1..s5.mp3 (har sahna uchun bitta narratsiya)  ->  assets/audio/voiceover.mp3 (45 s)
set -euo pipefail
cd "$(dirname "$0")/../assets/audio"
# sahna boshi + 0.6 s (sarlavha so'zlari shu paytda chiqa boshlaydi)
ffmpeg -y -loglevel error -i vo/s1.mp3 -i vo/s2.mp3 -i vo/s3.mp3 -i vo/s4.mp3 -i vo/s5.mp3 -filter_complex \
"[0:a]adelay=600|600[a];[1:a]adelay=8600|8600[b];[2:a]adelay=17600|17600[c];[3:a]adelay=26600|26600[d];[4:a]adelay=35600|35600[e];\
[a][b][c][d][e]amix=inputs=5:normalize=0,apad=whole_dur=45[o]" -map "[o]" -t 45 -ar 48000 -b:a 192k voiceover.mp3
echo "tayyor: assets/audio/voiceover.mp3"
