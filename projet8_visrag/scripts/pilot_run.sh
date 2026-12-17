#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
name=${1:?Pass a fresh run name starting with pilot-}
[[ "$name" =~ ^pilot-[a-zA-Z0-9_-]+$ ]] || exit 2
out=runs/$name
[[ ! -e "$out" ]] || { echo 'Existing run. Pick a new identifier.' >&2; exit 1; }
./scripts/ret.sh scripts/pilot_prepare.py "$out" "${2:-}"
sha256sum data/pilot/{gold.jsonl,questions.jsonl,sources.json} > "$out/input.sha256"
./scripts/ret.sh scripts/pilot_retrieve.py "$out" vis 2>&1 | tee "$out/vis.log"
./scripts/reader.sh scripts/pilot_retrieve.py "$out" text 2>&1 | tee "$out/text.log"
./scripts/reader.sh scripts/pilot_answer.py "$out" 2>&1 | tee "$out/reader.log"
./scripts/reader.sh scripts/pilot_audit.py "$out"
sha256sum scripts/pilot_* scripts/{reader_check,reader_fixture,reader_eval,ocr_check,text_search}.py references/*.lock.json > "$out/code.sha256"
