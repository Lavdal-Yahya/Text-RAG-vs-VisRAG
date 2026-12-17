"""Verify the locked split and time common renders, then fresh full-page OCR."""

import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

import fitz
from assets import CACHE, ROOT, digest
from final_common import DATA, QUALITIES, Measure, check, freeze, read, verify_file
from PIL import Image
from PIL import __version__ as pillow
from reader_assets import TESS, verify
from reader_fixture import degrade, save_json


def ocr(src, stem):
    args = [
        "tesseract",
        str(src),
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
    t = time.perf_counter()
    r = subprocess.run(
        args,
        check=False,
        text=True,
        capture_output=True,
        env={**os.environ, "OMP_THREAD_LIMIT": "2"},
    )
    dt = time.perf_counter() - t
    check(r.returncode == 0, (stem, r.stderr))
    return dict(
        seconds=dt,
        stderr=r.stderr,
        **{e: digest(stem.with_suffix("." + e)) for e in ("txt", "tsv")},
    )


def main(out):
    start = time.time()
    out.mkdir()
    verify_file(DATA / "v2.sha256")
    verify(ocr_only=True)
    freeze(
        out,
        "prepare.sha256",
        [
            DATA / "v2.sha256",
            ROOT.parent / "Projet_08_Protocole.md",
            *sorted((ROOT / "references").glob("*.lock.json")),
            *[
                ROOT / "scripts" / s
                for s in [
                    "reader.sh",
                    "ret.sh",
                    "final_common.py",
                    "final_prepare.py",
                    "reader_assets.py",
                    "assets.py",
                    "reader_fixture.py",
                    "ocr_check.py",
                    "text_search.py",
                    "pilot_retrieve.py",
                    "reader_check.py",
                    "reader_eval.py",
                ]
            ],
        ],
    )
    meta = {
        "start": start,
        "platform": platform.platform(),
        "python": sys.version,
        "pillow": pillow,
        "pymupdf": fitz.VersionBind,
        "tesseract": subprocess.check_output(["tesseract", "--version"], text=True),
        "gpu": subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,driver_version,memory.total,power.limit",
                "--format=csv",
            ],
            text=True,
        ),
    }
    save_json(out / "machine.json", meta)
    pages = read(DATA / "pages.json")
    check(len(pages) == 45, "pages")
    for v in QUALITIES:
        (out / v).mkdir()
    source = CACHE / "final"
    render = {}
    with Measure(False) as timing:
        for d in read(DATA / "sources.json"):
            path = source / (d["id"] + ".pdf")
            check(digest(path) == d["sha256"], d["id"])
            with fitz.open(path) as pdf:
                for key, r in pages.items():
                    if r["doc"] != d["id"]:
                        continue
                    t = time.perf_counter()
                    pix = pdf[r["pdf_page"] - 1].get_pixmap(dpi=200)
                    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                    render[key] = {"render_s": time.perf_counter() - t}
                    for v in QUALITIES:
                        t = time.perf_counter()
                        variant = im if v == "original" else degrade(im)
                        render[key][v + "_transform_s"] = time.perf_counter() - t
                        png = out / v / (key + ".png")
                        t = time.perf_counter()
                        variant.save(
                            png, format="PNG", dpi=(200, 200), compress_level=2
                        )
                        render[key][v + "_write_s"] = time.perf_counter() - t
                        check(digest(png) == r[v], key)
    check(len(render) == 45, "render")
    save_json(out / "render.json", {"pages": render, "resources": timing.stats})
    warm = ROOT / "runs/ocr-02/pages/p1.png"
    ocr(warm, out / "warm")
    log = {"pages": {}, "resources": {}, "warm": digest(warm)}
    for v in QUALITIES:
        log["pages"][v] = {}
        with Measure(False) as timing:
            with (out / (v + "-ocr.jsonl")).open("x") as f:
                for k in sorted(pages):
                    stem = out / v / k
                    row = dict(png=pages[k][v], **ocr(stem.with_suffix(".png"), stem))
                    log["pages"][v][k] = row
                    print(k, v, round(row["seconds"], 3))
                    print(json.dumps(dict(page=k, **row)), file=f, flush=True)
        log["resources"][v] = timing.stats
    save_json(out / "ocr.json", log)
    freeze(
        out,
        "pixels-ocr.sha256",
        [
            out / "render.json",
            out / "ocr.json",
            out / "machine.json",
            *[p for v in QUALITIES for p in sorted((out / v).glob("p*.*"))],
        ],
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
