#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/.runtime/lib:$PWD/.runtime/VisRAG/timm_modified"
export PYTHONDONTWRITEBYTECODE=1 HF_HOME="$PWD/.runtime/hf" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_HUB_DISABLE_TELEMETRY=1 OMP_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false
export PYTORCH_ALLOC_CONF=expandable_segments:True
exec "${RET_PYTHON:-$HOME/miniforge3/envs/ds/bin/python}" -u "$@"
