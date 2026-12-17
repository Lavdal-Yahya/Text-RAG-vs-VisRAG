"""Render synthetic controls and run Tesseract. No native PDF text or reference answers."""

import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import fitz
from assets import ROOT, digest
from PIL import Image, ImageDraw, ImageFont
from reader_assets import LOCK, TESS, verify
from reader_fixture import degrade, save_json


def synthetic_pages():
    source = ROOT / "runs/gpu-01/source/controle.pdf"
    with fitz.open(source) as pdf:
        for i, page in enumerate(pdf, 1):
            pix = page.get_pixmap(dpi=200)
            yield f"p{i}", Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    for key in ("p4", "p5"):
        with Image.open(ROOT / f"runs/ocr-02/pages/{key}.png") as im:
            yield key, im.convert("RGB")
    size = (1653, 2339)
    im = Image.new("RGB", size, "white")
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype("/usr/share/fonts/noto/NotoSans-Regular.ttf", 30)
    for i in range(48):
        s = f"Fiche {i + 1:02d}   Le secrétariat conserve une copie du dossier dans les archives du centre."
        if d.textlength(s, font) > 1500:
            raise ValueError("Overflow")
        d.text((80, 55 + 43 * i), s, font=font, fill="black")
    d.text(
        (80, 2180),
        "Billet de train pour le trajet vers le village côtier : 75 MRU.",
        font=font,
        fill="black",
    )
    yield "p6", im
    im = Image.new("RGB", size, "white")
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype("/usr/share/fonts/noto/NotoSansArabic-Regular.ttf", 52)
    for i, s in enumerate(
        [
            "النشرة البلدية",
            "زرعت البلدية 63 شجرة في الحديقة",
            "يعمل فريق الصيانة في الصباح",
        ]
    ):
        d.text(
            (1500, 300 + 200 * i),
            s,
            font=font,
            fill="black",
            anchor="rm",
            direction="rtl",
            language="ar",
        )
    yield "p7", im
    yield "p8", Image.new("RGB", size, "white")


def run(out):
    verify(ocr_only=True)
    out.mkdir(parents=True, exist_ok=False)
    meta = {
        "utc": datetime.now(UTC).isoformat(),
        "dpi": 200,
        "pdf_sha256": digest(ROOT / "runs/gpu-01/source/controle.pdf"),
        "tesseract": subprocess.check_output(
            ["tesseract", "--version"], text=True
        ).splitlines()[0],
        "tessdata": LOCK["tessdata_commit"],
        "pymupdf": fitz.VersionBind,
        "code_sha256": digest(Path(__file__)),
    }
    opts = [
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
    meta["options"] = opts
    meta["pages"] = {}
    start = time.perf_counter()
    pages = dict(synthetic_pages())
    meta["prepare_s"] = time.perf_counter() - start
    for variant in ("original", "degraded"):
        folder = out / variant
        folder.mkdir()
        rows = {}
        for key, im in pages.items():
            stem = folder / key
            png = stem.with_suffix(".png")
            (degrade(im) if variant == "degraded" else im).save(
                png,
                **({"dpi": (200, 200)} if variant == "degraded" or key > "p3" else {}),
            )
            if key <= "p5":
                suffix = "_degraded" if variant == "degraded" else ""
                if digest(png) != digest(ROOT / f"runs/ocr-02/pages/{key}{suffix}.png"):
                    raise ValueError("Rendering differs from reader control " + key)
            start = time.perf_counter()
            p = subprocess.run(
                ["tesseract", str(png), str(stem), "--tessdata-dir", str(TESS), *opts],
                capture_output=True,
                text=True,
                check=True,
                env={**os.environ, "OMP_THREAD_LIMIT": "2"},
            )
            rows[key] = dict(
                ocr_s=time.perf_counter() - start,
                stderr=p.stderr,
                **{
                    ext: digest(stem.with_suffix("." + ext))
                    for ext in ("png", "txt", "tsv")
                },
            )
            print(
                variant,
                key,
                round(rows[key]["ocr_s"], 3),
                stem.with_suffix(".txt").stat().st_size,
            )
        meta["pages"][variant] = rows
    save_json(out / "ocr.json", meta)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
