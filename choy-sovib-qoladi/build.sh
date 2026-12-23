#!/usr/bin/env bash
# Draws all frames, mixes the sound and writes the final MP4
set -euo pipefail; cd "$(dirname "$0")"
python3 sound.py; rm -rf out/frames
node render.mjs out/frames 1080 0 300 > out/test_a.log & a=$!; node render.mjs out/frames 1080 300 600 > out/test_b.log & b=$!; node render.mjs out/frames 1080 600 900 > out/test_c.log & c=$!
wait $a; wait $b; wait $c; [ "$(ls out/frames/*.jpg | wc -l)" = 900 ]
ffmpeg -v error -y -framerate 30 -i out/frames/f%04d.jpg -i out/sound.wav -af "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000" \
  -vf "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p" -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:v libx264 -preset medium -crf 16 -c:a aac -b:a 192k -t 30 -movflags +faststart out/choy-sovib-qoladi-30s.mp4
