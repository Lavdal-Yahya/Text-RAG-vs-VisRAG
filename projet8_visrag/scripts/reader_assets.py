"""Ressources figées de la validation du lecteur et de l’OCR."""

import json
import shutil
import sys

from assets import CACHE, ROOT, ensure

MODEL = CACHE / "qwen2vl"
TESS = CACHE / "tessdata"
LOCK = json.loads((ROOT / "references/qwen_ocr.lock.json").read_text())


def verify(fetch=False, ocr_only=False):
    entries = [
        (
            TESS,
            "https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/"
            + LOCK["tessdata_commit"]
            + "/",
            LOCK["langs"],
        )
    ]
    if not ocr_only:
        entries.append(
            (
                MODEL,
                "https://huggingface.co/"
                + LOCK["model"]
                + "/resolve/"
                + LOCK["revision"]
                + "/",
                sorted(LOCK["files"], key=lambda f: f["size"]),
            )
        )
    for folder, url, files in entries:
        for row in files:
            p = folder / row["name"]
            if (
                fetch
                and not p.exists()
                and shutil.disk_usage(ROOT).free < row["size"] + 2 * 1024**3
            ):
                raise RuntimeError("Insufficient space")
            ensure(url + row["name"], p, row["hash"], row["kind"] == "git-blob", fetch)


if __name__ == "__main__":
    verify("--fetch" in sys.argv, "--ocr-only" in sys.argv)
