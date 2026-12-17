#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="runs/${1:?give a new run name}"
[[ $1 =~ ^[a-zA-Z0-9_-]+$ ]] || exit 2
./scripts/ret.sh scripts/text_fixture.py "$out"
./scripts/reader.sh scripts/text_search.py build "$out"
./scripts/reader.sh scripts/text_search.py search "$out"
./scripts/reader.sh scripts/text_answer.py "$out"
./scripts/reader.sh scripts/text_audit.py "$out"
