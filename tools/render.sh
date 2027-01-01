#!/bin/bash
# usage: tools/render.sh <episode>   ->  shorts/<episode>.mp4. Needs .work/ep/$1.wav (tools/audio.py).
# Frames take about 10 to 15 minutes: start in the background. Run again after a stop, it goes on where it was.
# After a change to the episode, delete .work/frames/<episode> first.
set -e
cd "$(dirname "$0")/.."; O=shorts/$1.mp4; mkdir -p shorts
[ ! -e "$O" ] || { echo "$O exists already"; exit 1; }
node studio/render.cjs "$1" frames 30 1080
ffmpeg -v error -y -framerate 30 -i ".work/frames/$1/%05d.jpg" -i .work/ep/$1.wav -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 160k -shortest -movflags +faststart "$O"
cp .work/ep/$1.srt "shorts/$1.srt"
ffprobe -v error -select_streams v -show_entries stream=width,height,r_frame_rate:format=duration,size -of compact "$O"
