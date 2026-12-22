#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p assets/runtime
cd assets
release=https://github.com/ggml-org/llama.cpp/releases/download/b11713
model=NVIDIA-Nemotron-3.5-Bolt-74B-A9B-24GB
revision=e0fecb69cb3e5e4c5e8a056fa2aec98c78e91246
fetch() {
  if [[ ! -f "$2" ]]; then
    curl --fail --location --retry 3 --continue-at - "$1/$2" -o "$2.part"
    mv "$2.part" "$2"
  fi
  printf '%s  %s\n' "$3" "$2" | sha256sum --check -
}
archive=llama-b11713-bin-ubuntu-cuda-12.8-x64.tar.gz
fetch "$release" "$archive" 30dc1f29350c418195468d82256622a28a64d7ed89d928723cfdb04a04b04985
fetch "$release" "cudart-$archive" c7b740d16361d3309f20bb41718845729eacfdbebc92799cc3779c9e524c9085
tar -xzf "$archive" -C runtime
tar -xzf "cudart-$archive" -C runtime
fetch "https://huggingface.co/nvidia/$model-GGUF/resolve/$revision" "$model.gguf" 91d63363e782c8a3d5f4be42816eba8e0d42dd2530bd07a7d0d2dc440599af75
