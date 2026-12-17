"""Render and OCR only the pilot split, verifying each complete source PDF."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import fitz
from assets import CACHE, ROOT, digest, ensure
from PIL import Image
from reader_assets import TESS, verify
from reader_fixture import degrade, save_json


def main(out, fetch):
    verify(ocr_only=True)
    sources = json.loads((ROOT / "data/pilot/sources.json").read_text())
    for doc in sources:
        ensure(
            doc["url"],
            CACHE / "pilot" / (doc["key"] + ".pdf"),
            doc["sha256"],
            False,
            fetch,
        )
    out.mkdir(parents=True, exist_ok=False)
    variants = ["original", "degraded"]
    for v in variants:
        (out / v).mkdir()
    pages = {v: {} for v in variants}
    manifest = {}
    for doc in sources:
        with fitz.open(CACHE / "pilot" / (doc["key"] + ".pdf")) as pdf:
            for n in doc["pages"]:
                key = f"p{len(manifest) + 1:02d}"
                t = time.perf_counter()
                pix = pdf[n - 1].get_pixmap(dpi=200)
                im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                manifest[key] = {
                    "doc": doc["key"],
                    "pdf_page": n,
                    "size": im.size,
                    "render_s": time.perf_counter() - t,
                }
                for v in variants:
                    stem = out / v / key
                    (im if v == "original" else degrade(im)).save(
                        stem.with_suffix(".png"), dpi=(200, 200)
                    )
    for v in variants:
        for key in manifest:
            stem = out / v / key
            t = time.perf_counter()
            cmd = [
                "tesseract",
                str(stem.with_suffix(".png")),
                str(stem),
                "--tessdata-dir",
                str(TESS),
                "--dpi",
                "200",
                "-l",
                "fra+ara",
                "--oem",
                "1",
                "--psm",
                "3",
                "-c",
                "tessedit_create_txt=1",
                "-c",
                "tessedit_create_tsv=1",
            ]
            res = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                env={**os.environ, "OMP_THREAD_LIMIT": "2"},
            )
            pages[v][key] = dict(
                seconds=time.perf_counter() - t,
                stderr=res.stderr,
                **{e: digest(stem.with_suffix("." + e)) for e in ("txt", "tsv", "png")},
            )
            print(v, key, round(pages[v][key]["seconds"], 3))
    assert (
        len(manifest) == 9
        and len({r["png"] for rows in pages.values() for r in rows.values()}) == 18
    )
    save_json(
        out / "ocr.json",
        {
            "manifest": manifest,
            "pages": pages,
            "code": digest(Path(__file__)),
            "sources": digest(ROOT / "data/pilot/sources.json"),
        },
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]), "--fetch" in sys.argv)
