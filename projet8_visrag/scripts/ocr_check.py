"""Full-page OCR and measurement on fixed regions, with no answers used by Tesseract."""

import argparse
import csv
import json
import os
import subprocess
import time
import unicodedata
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from assets import ROOT, digest
from reader_assets import LOCK, TESS, verify
from reader_fixture import save_json, setup


def normalize(s):
    s = unicodedata.normalize("NFC", s)
    return " ".join("".join(ch for ch in s if unicodedata.category(ch) != "Cf").split())


def distance(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        row = [i]
        for j, y in enumerate(b, 1):
            row.append(min(prev[j] + 1, row[-1] + 1, prev[j - 1] + (x != y)))
        prev = row
    return prev[-1]


def read_regions(tsv, regions):
    with tsv.open(encoding="utf-8") as file:
        words = [
            w
            for w in csv.DictReader(file, delimiter="\t", quoting=csv.QUOTE_NONE)
            if w["level"] == "5"
        ]
    for lang, (left, top, right, bottom), gold in regions:
        # Retain Tesseract's logical reading order (including RTL).
        s = normalize(
            " ".join(
                w["text"]
                for w in words
                if left <= int(w["left"]) + int(w["width"]) / 2 < right
                and top <= int(w["top"]) + int(w["height"]) / 2 < bottom
            )
        )
        ref = normalize(gold)
        yield {
            "group": lang,
            "reference": ref,
            "observed": s,
            "edits": distance(ref, s),
            "characters": len(ref),
        }


def run(out, languages):
    verify(ocr_only=True)
    out.mkdir(parents=True, exist_ok=False)
    zones = setup(out)
    raw = out / "ocr"
    raw.mkdir()
    checks = []
    timings = []
    for quality, suffix in [("original", ""), ("degraded", "_degraded")]:
        for key, regions in zones.items():
            stem = key + suffix
            cmd = [
                "tesseract",
                str(out / "pages" / (stem + ".png")),
                str(raw / stem),
                "--tessdata-dir",
                str(TESS),
                "--dpi",
                "200",
                "-l",
                languages,
                "--oem",
                "1",
                "--psm",
                "3",
                "-c",
                "tessedit_create_txt=1",
                "-c",
                "tessedit_create_tsv=1",
            ]
            t = time.perf_counter()
            p = subprocess.run(cmd, check=True, capture_output=True, text=True)
            elapsed = time.perf_counter() - t
            timings.append(
                {
                    "page": key,
                    "quality": quality,
                    "seconds": round(elapsed, 5),
                    "stderr": p.stderr,
                }
            )
            if not (raw / (stem + ".txt")).read_text().strip():
                raise RuntimeError("Empty OCR: " + stem)
            for rec in read_regions(raw / (stem + ".tsv"), regions):
                checks.append(dict(page=key, quality=quality, **rec))
    groups = defaultdict(
        lambda: {"regions": 0, "exact": 0, "edits": 0, "characters": 0}
    )
    for row in checks:
        g = groups[row["quality"] + "_" + row["group"]]
        g["regions"] += 1
        g["exact"] += int(row["edits"] == 0)
        for k in ("characters", "edits"):
            g[k] += row[k]
    for g in groups.values():
        g["cer"] = g["edits"] / g["characters"]
    save_json(out / "ocr_zones.json", checks)
    save_json(
        out / "ocr_summary.json",
        {
            "timestamp": datetime.now(UTC).isoformat(),
            "tesseract": subprocess.check_output(
                ["tesseract", "--version"], text=True
            ).splitlines()[0],
            "tessdata_revision": LOCK["tessdata_commit"],
            "settings": cmd[4:],
            "timings": timings,
            "groups": groups,
            "threads": os.environ.get("OMP_THREAD_LIMIT"),
            "code": {
                p.name: digest(p)
                for p in [Path(__file__), ROOT / "scripts/reader_fixture.py"]
            },
        },
    )
    print(json.dumps(groups, indent=2, ensure_ascii=False))
    for r in checks:
        if r["edits"]:
            print(r["page"], r["quality"], r["reference"], "=>", r["observed"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "--languages", choices=("fra+ara", "ara+fra", "ara"), default="fra+ara"
    )
    args = parser.parse_args()
    run(args.out, args.languages)
