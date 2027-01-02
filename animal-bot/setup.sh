#!/usr/bin/env bash
# Free tools. "voice" also downloads the voice and the speech checker (about 1 GB, kept in SHORTS_MODELS).
set -euo pipefail
cd "$(dirname "$0")"
sudo=""; [ "$(id -u)" = 0 ] || sudo=sudo
if [ "${1:-}" = draw ]; then
  python3 -m pip install -q "bpy==5.3.1" "numpy<3" scikit-image
  $sudo apt-get update -qq && $sudo apt-get install -y -qq libxi6 libxrender1 libxkbcommon0 libgl1 libegl1 libsm6 libxfixes3 libxxf86vm1 >/dev/null
else
  python3 -m pip install -q -r requirements.txt
  which ffmpeg >/dev/null || { $sudo apt-get update -qq && $sudo apt-get install -y -qq ffmpeg; }
fi
if [ "${1:-}" = voice ]; then
  M="${SHORTS_MODELS:-$HOME/.cache/shorts-models}"; mkdir -p "$M"; T="$(mktemp -d)"
  get() { [ -d "$M/$2" ] || { curl -fsSL "https://github.com/k2-fsa/sherpa-onnx/releases/download/$1/$2.tar.bz2" -o "$T/m" && tar xjf "$T/m" -C "$M" --no-same-owner; }; }
  get tts-models kokoro-multi-lang-v1_0
  get asr-models sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8
fi
echo ready
