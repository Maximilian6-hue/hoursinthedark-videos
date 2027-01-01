#!/bin/bash
# usage: tools/render.sh <slug>   ->  shorts/<slug>.mp4, checked
set -e
cd "$(dirname "$0")/.."; O=shorts/$1.mp4; mkdir -p shorts
[ ! -e "$O" ] || { echo "$O exists already"; exit 1; }
(cd .work/short && npx -y hyperframes@0.10.85 render -w 4 -o ../raw.mp4 2>&1 | tail -3)
ffmpeg -v error -y -i .work/raw.mp4 -c:v libx264 -preset medium -crf 21 -pix_fmt yuv420p -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 160k -t 61 -movflags +faststart "$O"
cp .work/short/transcript.srt "shorts/$1.srt"
ffprobe -v error -select_streams v -show_entries stream=width,height,r_frame_rate:format=duration,size -of compact "$O"
