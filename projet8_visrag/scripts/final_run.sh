#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
name=${1:?Specify a final run name}
[[ "$name" =~ ^final-[a-zA-Z0-9_-]+$ ]] || exit 2
out=runs/$name
if [[ ! -e "$out" ]]; then
  ./scripts/ret.sh scripts/final_prepare.py "$out" 2>&1 | tee "$out-prepare.log"
fi
sha256sum --quiet -c data/final/v2.sha256
sha256sum --quiet -c "$out/prepare.sha256"
sha256sum --quiet -c "$out/pixels-ocr.sha256"
if [[ ! -e "$out/model-code.sha256" ]]; then
  sha256sum scripts/final_{run.sh,retrieve.py,answer.py,metrics.py,preflight.py} "$out/"{prepare,pixels-ocr}.sha256 > "$out/model-code.sha256"
fi
sha256sum --quiet -c "$out/model-code.sha256"
./scripts/reader.sh scripts/final_metrics.py
if [[ ! -e "$out/preflight.json" ]]; then ./scripts/reader.sh scripts/final_preflight.py "$out"; fi
for m in vis text; do
  if [[ -e "$out/$m-index.sha256" ]]; then sha256sum --quiet -c "$out/$m-index.sha256"; continue; fi
  launcher=reader
  if [[ "$m" == vis ]]; then launcher=ret; fi
  "./scripts/$launcher.sh" scripts/final_retrieve.py "$out" "$m" 2>&1 | tee "$out/$m-$(date +%s).log"
done
if [[ ! -e "$out/C.sha256" ]]; then
  ./scripts/reader.sh scripts/final_answer.py "$out" 2>&1 | tee "$out/reader-$(date +%s).log"
fi
for part in AB C; do sha256sum --quiet -c "$out/$part.sha256"; done
