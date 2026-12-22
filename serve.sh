#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/assets"
export LD_LIBRARY_PATH="$PWD/runtime/llama-b11713:$PWD/runtime/cudart-llama-b11713-bin-ubuntu-cuda-12.8-x64"
exec runtime/llama-b11713/llama-server \
  -m NVIDIA-Nemotron-3.5-Bolt-74B-A9B-24GB.gguf -a bolt \
  --host 127.0.0.1 --port 18713 -ngl 999 --flash-attn on --jinja \
  --parallel 1 --ctx-size 32768 --no-cache-prompt --cache-ram 0 \
  --reasoning-format deepseek --temp 1 --top-p 0.95
