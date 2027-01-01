#!/bin/bash
# usage: tools/render.sh <episode>   ->  shorts/<episode>.mp4. Needs .work/short/assets/mix.wav (tools/audio.py).
# Frames take about 10 to 15 minutes: start in the background. Run again after a stop, it goes on where it was.
# After a change to the episode, delete .work/frames/<episode> first.
set -e
cd "$(dirname "$0")/.."; O=shorts/$1.mp4; mkdir -p shorts
[ ! -e "$O" ] || { echo "$O exists already"; exit 1; }
node studio/render.cjs "$1" frames 30 1080
[ "$(ls .work/frames/$1/*.jpg | wc -l)" = 1830 ] || { echo "frames missing"; exit 1; }
ffmpeg -v error -y -framerate 30 -i ".work/frames/$1/%05d.jpg" -i .work/short/assets/mix.wav -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 160k -t 61 -movflags +faststart "$O"
cp .work/short/transcript.srt "shorts/$1.srt"
ffprobe -v error -select_streams v -show_entries stream=width,height,r_frame_rate:format=duration,size -of compact "$O"
