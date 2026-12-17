"""Compare deterministic outputs, excluding times and memory measurements."""

import json
import sys
from pathlib import Path

from assets import digest
from reader_eval import read, require


def compare(a, b):
    for name in (
        "input.sha256",
        "original/vis.npy",
        "degraded/vis.npy",
        "original/index.npy",
        "degraded/index.npy",
        "vis/queries.npy",
        "text/queries.npy",
    ):
        require(digest(a / name) == digest(b / name), name)
    n = 0
    for v in ("original", "degraded"):
        for p in read(a / "ocr.json")["manifest"]:
            for ext in ("png", "txt", "tsv"):
                require(
                    digest(a / v / (p + "." + ext)) == digest(b / v / (p + "." + ext)),
                    p,
                )
                n += 1
        for m in ("text", "vis"):

            def ranks(out, v=v, m=m):
                entries = read(out / m / "search.json")["variants"][v]["rankings"]
                return {
                    k: (r["order"], r["scores"], r["window_scores"])
                    for k, r in entries.items()
                }

            require(ranks(a) == ranks(b), (v, m))
    count = 0
    for part in ("AB", "C"):

        def trace(out, part=part):
            rows = [
                json.loads(s)
                for s in (out / f"generations-{part}.jsonl").read_text().splitlines()
            ]
            return [
                {k: v for k, v in r.items() if k not in ("prepare_s", "generate_s")}
                for r in rows
            ]

        left = trace(a)
        require(left == trace(b), part)
        count += len(left)
    require(n == 54 and count == 36, "Incomplete")
    print(
        "54 identical PNG/TXT/TSV files, six identical vector matrices, identical rankings and 36 identical generation records excluding times."
    )


if __name__ == "__main__":
    compare(Path(sys.argv[1]), Path(sys.argv[2]))
