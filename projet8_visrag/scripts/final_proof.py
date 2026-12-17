"""Review candidates after inference, hiding phase and generated responses."""

import random
import sys
from pathlib import Path

from final_common import DATA, read, rows
from PIL import Image
from reader_fixture import save_json


def run(out, dest):
    dest.mkdir(parents=True, exist_ok=True)
    audit = read(out / "audit.json")
    keys = sorted({r["proof_key"] for r in audit["records"] if r["proof_key"]})
    random.Random(42).shuffle(keys)
    pages = read(DATA / "pages.json")
    gold = {g["id"]: g for g in rows(DATA / "gold.jsonl")}
    qs = {q["id"]: q["question"] for q in rows(DATA / "questions.jsonl")}
    mapping = {}
    for i, k in enumerate(keys, 1):
        key, method, v = k.split("-")
        g = gold[key]
        p = g["page"]
        label = f"e{i:02d}"
        mapping[label] = k
        print(label, key, method)
        (dest / (label + ".question")).write_text(qs[key])
        if method == "text":
            (dest / (label + ".txt")).write_text((out / v / (p + ".txt")).read_text())
            continue
        with Image.open(out / "review-pixels" / (v + "-" + p + ".png")) as im:
            w, h = pages[p]["size"]
            blocks = []
            for x, y, u, z in g["context"]:
                b = im.crop(
                    (
                        max(0, round(x * im.width / w) - 10),
                        max(0, round(y * im.height / h) - 10),
                        min(im.width, round(u * im.width / w) + 10),
                        min(im.height, round(z * im.height / h) + 10),
                    )
                )
                blocks.append(b)
            canvas = Image.new(
                "RGB",
                (
                    max(b.width for b in blocks),
                    sum(b.height for b in blocks) + 10 * len(blocks),
                ),
                "#eee",
            )
            y = 0
            for b in blocks:
                canvas.paste(b, (0, y))
                y += b.height + 10
            canvas.save(dest / (label + ".png"))
    save_json(dest / "mapping.json", mapping)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
