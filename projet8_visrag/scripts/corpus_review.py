"""Build an offline review page. Original sources and rendered pages stay in the local cache."""

import json
from pathlib import Path

from assets import ROOT

DATA = ROOT / "data/final"


def records(name):
    return [json.loads(s) for s in (DATA / name).read_text().splitlines()]


qs = records("questions.jsonl")
labels = records("gold.jsonl")
payload = {
    "pages": json.loads((DATA / "pages.json").read_text()),
    "docs": {d["id"]: d for d in json.loads((DATA / "sources.json").read_text())},
    "items": [dict(q, **a) for q, a in zip(qs, labels, strict=True)],
}
template = Path(__file__).with_name("corpus_review.html").read_text()
(DATA / "review.html").write_text(
    template.replace(
        "/*DATA*/null", json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    )
)
