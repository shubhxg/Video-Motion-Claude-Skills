#!/bin/bash
# Render every scene, mix sound, join and check. usage: bash build.sh <out_name>
set -e; OUT=${1:-reel}
rm -f scenes/*.mp4; python3 render.py >/dev/null; python3 mix.py
ffmpeg -v error -y -i audio/mix_raw.wav -af loudnorm=I=-15:TP=-1.5:LRA=11 -ar 48000 audio/mix.wav
N=$(ls scenes/s*.mp4 | wc -l); (for i in $(seq 0 $((N-1))); do printf "file 's%02d.mp4'\n" $i; done) > scenes/list.txt
ffmpeg -v error -y -f concat -safe 0 -i scenes/list.txt -c copy video_only.mp4
ffmpeg -v error -y -i video_only.mp4 -i audio/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest $OUT.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 $OUT.mp4
ffmpeg -i $OUT.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|Peak:" | tail -2
