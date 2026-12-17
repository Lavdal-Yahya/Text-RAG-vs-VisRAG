"""Build only the final split. No retrieval or reader models and no access to the answer key."""

import argparse
import hashlib
import io
import json
import random
import re

import fitz
from assets import CACHE, ROOT, digest, ensure
from PIL import Image
from reader_fixture import degrade, save_json

DATA = ROOT / "data/final"
SOURCES = CACHE / "final"
RENDERS = SOURCES / "render"


def read(p):
    return json.loads(p.read_text())


def check(condition, message):
    if not condition:
        raise ValueError(message)


def run(fetch=False):
    docs = read(DATA / "sources.json")
    pilot = {r["sha256"] for r in read(ROOT / "data/pilot/sources.json")}
    pixels = {digest(f) for f in (ROOT / "runs/pilot-01/original").glob("*.png")}
    check(len({s["sha256"] for s in docs}) == len(docs) == 15, "Duplicate documents")
    rng = random.Random(42)
    ids = [f"p{i:03d}" for i in range(1, 46)]
    rng.shuffle(ids)
    rows = {}
    dest = DATA / "pages.json"
    old = read(dest) if dest.exists() else {}
    for variant in ["original", "degraded"]:
        (RENDERS / variant).mkdir(exist_ok=True, parents=True)
    for s in docs:
        path = SOURCES / (s["id"] + ".pdf")
        check(
            s["sha256"] not in pilot and len(set(s["pages"])) == 3,
            "Pilot or repeated page",
        )
        ensure(s["url"], path, s["sha256"], False, fetch)
        with fitz.open(path) as pdf:
            for number in s["pages"]:
                page = pdf[number - 1]
                key = ids.pop()
                pix = page.get_pixmap(dpi=200)
                im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                # Only used to verify the source type. No native text is saved for retrieval.
                t = page.get_text()
                arabic = len(re.findall("[\u0600-\u06ff\ufb50-\ufdff\ufe70-\ufeff]", t))
                latin = len(re.findall("[a-zA-Z]", t))
                coverage = max(
                    [0]
                    + [
                        abs(fitz.Rect(img["bbox"]) & page.rect) / abs(page.rect)
                        for img in page.get_image_info()
                    ]
                )
                if s["group"] == "scan-fr":
                    check(coverage > 0.96, (key, coverage))
                else:
                    check(
                        latin > 60 and (s["group"] != "natif-fr-ar" or arabic > 50),
                        (key, latin, arabic),
                    )
                r = {
                    "doc": s["id"],
                    "pdf_page": number,
                    "group": s["group"],
                    "size": im.size,
                    "latin": latin,
                    "arabic": arabic,
                    "largest_image": round(coverage, 4),
                }
                for v, raster in [("original", im), ("degraded", degrade(im))]:
                    f = RENDERS / v / (key + ".png")
                    buf = io.BytesIO()
                    raster.save(buf, format="PNG", dpi=(200, 200), compress_level=2)
                    h = hashlib.sha256(buf.getbuffer()).hexdigest()
                    if old:
                        check(old[key][v] == h, "Render mismatch " + str(f))
                    if f.exists():
                        check(digest(f) == h, "Modified PNG " + str(f))
                    else:
                        f.write_bytes(buf.getbuffer())
                    check(h not in pixels, "Duplicate page")
                    pixels.add(h)
                    r[v] = h
                rows[key] = r
    check(len(rows) == 45, "Incomplete corpus")
    result = json.loads(json.dumps(dict(sorted(rows.items()))))
    if dest.exists():
        check(read(dest) == result, "Renders differ from existing manifest")
    else:
        save_json(dest, result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fetch", action="store_true")
    run(parser.parse_args().fetch)
