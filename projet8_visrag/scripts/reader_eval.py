"""Audit inputs and token traces, score short answers, and compare repeated runs."""

import argparse
import json
import statistics
import unicodedata
from collections import defaultdict
from pathlib import Path

from assets import digest
from reader_assets import LOCK, MODEL
from tokenizers import Tokenizer


def norm(s):
    text = unicodedata.normalize("NFC", s).casefold()
    return "".join(
        str(unicodedata.decimal(c)) if c.isdecimal() else c
        for c in text
        if not c.isspace() and unicodedata.category(c) != "Cf"
    ).removesuffix(".")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def read(path):
    return json.loads(path.read_text())


def audit(source, out, tokenizer):
    meta = read(out / "run.json")
    require(
        meta["revision"] == LOCK["revision"] and meta["model"] == LOCK["model"],
        "Revision",
    )
    for name in ["questions.json", "ocr_summary.json", "pages_sha256.json"]:
        require(digest(source / name) == meta["sha256"][name], name)
    require(digest(out / "answers.jsonl") == meta["answers_sha256"], "Changed answers")
    qs = read(source / "questions.json")
    refs = read(source / "gold.json")
    pages = read(source / "pages_sha256.json")
    expected = {
        (quality, mode, q["id"]): q
        for q in qs
        for quality in ("original", "degraded")
        for mode in ("image", "ocr", "transcript")
        if mode != "transcript" or (quality == "original" and q["page"] in ("p4", "p5"))
    }
    require(
        len(expected) == meta["count"] == 66 and {q["id"] for q in qs} == set(refs),
        "Coverage",
    )
    groups = defaultdict(list)
    trace = {}
    for line in (out / "answers.jsonl").read_text().splitlines():
        r = json.loads(line)
        mode = r["mode"]
        quality = r["quality"]
        name = r["id"]
        key = quality, mode, name
        q = expected.pop(key)
        require(
            all(r[k] == q[k] for k in q)
            and q["question"] in r["prompt"]
            and meta["system"] in r["prompt"],
            key,
        )
        stem = q["page"] + ("_degraded" if quality == "degraded" else "")
        if mode == "image":
            path = source / "pages" / (stem + ".png")
            require(
                r["visual_tokens"] == 1260
                and r["grid"] == [1, 84, 60]
                and "<|image_pad|>" in r["prompt"]
                and pages[path.name] == r["sha256"],
                key,
            )
        else:
            path = source / mode / (stem + ".txt")
            require(
                not r["visual_tokens"]
                and r["grid"] is None
                and path.read_text() in r["prompt"]
                and "<|image_pad|>" not in r["prompt"],
                key,
            )
        require(digest(path) == r["sha256"], key)
        ids = r["output_ids"]
        require(
            0 < len(ids) <= 48
            and tokenizer.decode(ids, skip_special_tokens=True) == r["answer"],
            key,
        )
        trace[key] = (ids, r["prompt"], r["sha256"], r["input_tokens"])
        r["correct"] = norm(r["answer"]) in {norm(a) for a in refs[name]}
        groups[quality + "_" + mode].append(r)
    require(not expected, "Missing generations")
    scores = {}
    for k, rows in groups.items():
        answerable = [r for r in rows if not r["id"].startswith("absent")]
        absent = [r for r in rows if r not in answerable]
        ok = {r["id"]: r["correct"] for r in rows}
        scores[k] = {
            "answered_exact": sum(r["correct"] for r in answerable),
            "answerable": len(answerable),
            "refused_exact": sum(r["correct"] for r in absent),
            "absent": len(absent),
            "pairs": {
                p: ok[p + "_p4"] and ok[p + "_p5"]
                for p in ("salle", "jour_ar", "jour_fr", "places")
            },
            "ended": sum(r["ended"] for r in rows),
            "empty": sum(not r["answer"].strip() for r in rows),
            "median_s": statistics.median(r["seconds"] for r in rows),
            "input_range": [
                min(r["input_tokens"] for r in rows),
                max(r["input_tokens"] for r in rows),
            ],
            "answers": {
                r["id"]: {
                    "actual": r["answer"],
                    "expected": refs[r["id"]],
                    "exact": r["correct"],
                }
                for r in rows
            },
        }
        print(out, k, {x: y for x, y in scores[k].items() if x != "answers"})
    (out / "scores.json").write_text(
        json.dumps(
            {
                "scoring_sha256": digest(Path(__file__)),
                "gold_sha256": digest(source / "gold.json"),
                "groups": scores,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    return trace


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--repeat", nargs=2, type=Path, metavar=("SOURCE", "OUT"))
    args = parser.parse_args()
    tokenizer = Tokenizer.from_file(str(MODEL / "tokenizer.json"))
    a = audit(args.source, args.out, tokenizer)
    if args.repeat:
        source2, out2 = args.repeat
        b = audit(source2, out2, tokenizer)
        for file in [
            "pages_sha256.json",
            "gold.json",
            "questions.json",
            "ocr_zones.json",
        ] + [str(p.relative_to(args.source)) for p in (args.source / "ocr").iterdir()]:
            require(digest(args.source / file) == digest(source2 / file), file)
        require(a == b, "Differences in repeated generation")
        print("Identical OCR files, inputs and generated tokens:", len(a))
