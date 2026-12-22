#!/usr/bin/env bash
# Frames + sound -> Instagram-ready MP4
set -euo pipefail; cd "$(dirname "$0")"
[ "$(ls out/frames/*.jpg | wc -l)" = 300 ] || { echo "300 frames expected"; exit 1; }
ffmpeg -v error -y -framerate 30 -i out/frames/f%04d.jpg -i out/sound.wav -af "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000" \
  -vf "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p" -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:v libx264 -preset slow -crf 17 -maxrate 18M -bufsize 30M -c:a aac -b:a 192k -t 10 -movflags +faststart out/qadimgi-misr-10s.mp4
