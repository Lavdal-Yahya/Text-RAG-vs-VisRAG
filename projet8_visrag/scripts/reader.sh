#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
unset PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 HF_HOME="$PWD/.runtime/hf-reader"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export OMP_THREAD_LIMIT=2 OMP_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false PYTORCH_ALLOC_CONF=expandable_segments:True
exec "${READER_PYTHON:-$HOME/miniforge3/envs/ds/bin/python}" -u "$@"
