#!/usr/bin/env bash
# lastframe.sh - grab frames from a video for chaining, review and repair (ffmpeg, free).
# usage: lastframe.sh VIDEO [--last | --at SECONDS | --every SECONDS] [OUTDIR]
set -euo pipefail
v="${1:?video}"; mode="${2:---last}"; arg="${3:-}"
case "$mode" in
  --last)  out="${arg:-frames}"; mkdir -p "$out"
           ffmpeg -v error -sseof -0.1 -i "$v" -frames:v 1 -y "$out/last.png"; echo "$out/last.png";;
  --at)    out="${4:-frames}"; mkdir -p "$out"
           ffmpeg -v error -ss "$arg" -i "$v" -frames:v 1 -y "$out/at_${arg}.png"; echo "$out/at_${arg}.png";;
  --every) out="${4:-frames}"; mkdir -p "$out"
           ffmpeg -v error -i "$v" -vf "fps=1/${arg:-1},scale=640:-2" -y "$out/f_%03d.png"; ls "$out" | head -60;;
  *) echo "usage: $0 VIDEO [--last|--at S|--every S] [OUTDIR]"; exit 2;;
esac
