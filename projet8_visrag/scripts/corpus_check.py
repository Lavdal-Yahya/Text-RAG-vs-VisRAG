"""Integrity and split checks. Independent of retrieval, generation and Tesseract."""

import json
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np
from assets import ROOT, digest
from corpus import DATA, RENDERS, SOURCES, check, read
from PIL import Image
from reader_fixture import save_json


def rows(name):
    return [json.loads(s) for s in (DATA / name).read_text().splitlines()]


def fingerprint(path):
    # Normalized ink density by cell. Used for template inspection only.
    with Image.open(path) as im:
        ink = (
            255
            - np.array(
                im.convert("L").resize((192, 256), Image.Resampling.BOX), dtype=float
            ).ravel()
        )
    return ink / np.linalg.norm(ink)


def run():
    docs = read(DATA / "sources.json")
    pilot = read(ROOT / "data/pilot/sources.json")
    pages = read(DATA / "pages.json")
    qs = rows("questions.jsonl")
    gold = rows("gold.jsonl")
    check(
        len(docs) == len({d["id"] for d in docs}) == 15 and len(pages) == 45,
        "Source count",
    )
    check(len({d["sha256"] for d in docs + pilot}) == 18, "Document overlap")
    check(
        len(qs)
        == len(gold)
        == len({r["id"] for r in qs})
        == len({r["question"] for r in qs})
        == 30,
        "Question count",
    )
    check(
        all(set(r) == {"id", "question"} for r in qs)
        and [r["id"] for r in gold] == [r["id"] for r in qs],
        "Query isolation",
    )
    check(len({r["page"] for r in gold}) == 30, "Repeated targets")
    check(
        not {r["question"] for r in qs}.intersection(
            r["question"] for r in rows("../pilot/questions.jsonl")
        ),
        "Pilot question",
    )
    used = Counter(pages[r["page"]]["doc"] for r in gold)
    for d in docs:
        doc = d["id"]
        check(digest(SOURCES / (doc + ".pdf")) == d["sha256"], doc)
        group = [r for r in pages.values() if r["doc"] == doc]
        check(
            len(group) == 3
            and used[doc] == 2
            and sorted(r["pdf_page"] for r in group) == d["pages"],
            doc,
        )
        check(all(r["group"] == d["group"] for r in group), doc)
    quotas = {"natif-fr": [4, 3, 3], "scan-fr": [3, 4, 3], "natif-fr-ar": [3, 3, 4]}
    for g, expected in quotas.items():
        check(sum(r["group"] == g for r in pages.values()) == 15, g)
        check(
            [
                sum(r["group"] == g and r["type"] == k for r in gold)
                for k in ["texte", "tableau", "mise en page"]
            ]
            == expected,
            g,
        )
    check(sum(r["requires_arabic"] for r in gold) == 5, "Arabic coverage")
    for r in gold:
        p = pages[r["page"]]
        check(
            r["answers"]
            and r["zones"]
            and r["page"] != r["competitor"]
            and r["group"] == p["group"] == pages[r["competitor"]]["group"],
            r["id"],
        )
        for x, y, u, v in r["context"] + [box for box, s in r["zones"]]:
            check(0 <= x < u <= p["size"][0] and 0 <= y < v <= p["size"][1], r["id"])
    signatures = {}
    hashes = set()
    for k, p in pages.items():
        for v in ("original", "degraded"):
            path = RENDERS / v / (k + ".png")
            check(digest(path) == p[v] and p[v] not in hashes, k)
            hashes.add(p[v])
            with Image.open(path) as im:
                check(list(im.size) == p["size"] and im.mode == "RGB", k)
            if v == "original":
                signatures[k] = fingerprint(path)
    previous = {
        f.stem: fingerprint(f)
        for f in sorted((ROOT / "runs/pilot-01/original").glob("*.png"))
    }
    check(len(previous) == 9, "Pilot pages missing")

    def closest(pairs):
        return sorted(
            [{"a": a, "b": b, "similarity": round(float(s), 6)} for s, a, b in pairs],
            key=lambda r: -r["similarity"],
        )[:12]

    here = closest(
        (signatures[a] @ signatures[b], a, b) for a, b in combinations(pages, 2)
    )
    cross = closest(
        (u @ v, a, b) for a, u in signatures.items() for b, v in previous.items()
    )
    report = {
        "sources": len(docs),
        "pages": len(pages),
        "variants": len(hashes),
        "targets": len(gold),
        "distractors": sorted(set(pages) - {r["page"] for r in gold}),
        "quotas_text_table_layout": quotas,
        "arabic_required": sum(r["requires_arabic"] for r in gold),
        "regions": sum(len(r["zones"]) for r in gold),
        "closest_layouts": here,
        "pilot_comparison": cross,
        "sha256": {
            p.name: digest(p)
            for p in [
                DATA / f
                for f in ("sources.json", "pages.json", "questions.jsonl", "gold.jsonl")
            ]
            + [
                Path(__file__),
                ROOT / "scripts/corpus.py",
                ROOT / "scripts/reader_fixture.py",
            ]
        },
    }
    save_json(DATA / "audit.json", report)
    print(
        "Checked", len(hashes), "images and", len(gold), "annotations. Similar layouts:"
    )
    for row in here[:8]:
        print(
            row["similarity"],
            *(
                pages[row[k]]["doc"] + "-" + str(pages[row[k]]["pdf_page"])
                for k in ("a", "b")
            ),
        )
    print("Closest pilot page", cross[0])


if __name__ == "__main__":
    run()
