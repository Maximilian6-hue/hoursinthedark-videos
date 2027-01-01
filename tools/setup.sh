#!/bin/bash
# Prepares .work/ (ignored by git): Kokoro voice, GSAP. Safe to run again.
set -e
cd "$(dirname "$0")/.."; mkdir -p .work/kokoro .work/short/assets; cd .work
[ -x venv/bin/python ] || python3 -m venv venv
venv/bin/pip -q install kokoro-onnx soundfile scipy numpy
B=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.int8.onnx voices-v1.0.bin; do [ -s kokoro/$f ] || { curl -fsSL --retry 3 -o kokoro/$f.part $B/$f && mv kokoro/$f.part kokoro/$f; }; done
[ -s short/assets/gsap.min.js ] || { npm pack --silent gsap@3.15.0 >/dev/null; tar -xzf gsap-3.15.0.tgz package/dist/gsap.min.js; mv package/dist/gsap.min.js short/assets/; rm -rf package gsap-3.15.0.tgz; }
echo ready
