"""Score the frozen pilot after all model calls. Recompute ranks from disk on CPU."""

import json
import statistics
import sys
from pathlib import Path

import numpy as np
from assets import ROOT, digest
from ocr_check import read_regions
from reader_assets import MODEL
from reader_eval import norm, read, require
from reader_fixture import save_json
from tokenizers import Tokenizer


def lines(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def audit(out):
    data = ROOT / "data/pilot"
    for row in (out / "input.sha256").read_text().splitlines():
        sha, name = row.split(maxsplit=1)
        require(sha == digest(ROOT / name), "Changed inputs")
    gold = {r["id"]: r for r in lines(data / "gold.jsonl")}
    qs = {r["id"]: r["question"] for r in lines(data / "questions.jsonl")}
    require(len(gold) == 6 and qs.keys() == gold.keys(), "Question coverage")
    ocr = read(out / "ocr.json")
    reader = read(out / "reader.json")
    tok = Tokenizer.from_file(str(MODEL / "tokenizer.json"))
    a = {}
    for part in ("AB", "C"):
        src = out / f"generations-{part}.jsonl"
        require(
            digest(src) == reader[part] == read(out / f"freeze-{part}.json")["sha256"],
            "Generation hash",
        )
        for r in lines(src):
            key = r["phase"], r["method"], r["id"]
            require(key not in a and r["phase"] in part, key)
            a[key] = r
    require(len(a) == 36, "Incomplete generations")
    report = {"methods": {}, "ocr": {}, "code": digest(Path(__file__))}
    for v, pages in ocr["pages"].items():
        zones = []
        require(len(pages) == 9, "Page coverage")
        for p, row in pages.items():
            for ext in ["png", "txt", "tsv"]:
                require(digest(out / v / (p + "." + ext)) == row[ext], p)
        for k, g in gold.items():
            zones.extend(
                read_regions(
                    out / v / (g["page"] + ".tsv"),
                    [(k, box, ref) for box, ref in g["zones"]],
                )
            )
        edits = sum(s["edits"] for s in zones)
        chars = sum(s["characters"] for s in zones)
        report["ocr"][v] = {
            "ocr_s": sum(p["seconds"] for p in pages.values()),
            "cer": edits / chars,
            "edits": edits,
            "characters": chars,
            "zones": zones,
        }
        print(v, "CER", edits, chars)
    for m in ["text", "vis"]:
        meta = read(out / m / "search.json")
        require(
            meta["qs_sha256"] == digest(data / "questions.jsonl")
            and meta["queries"] == digest(out / m / "queries.npy"),
            "Query inputs",
        )
        queries = np.load(out / m / "queries.npy", allow_pickle=False).astype(float)
        require(
            len(queries) == 6
            and np.allclose(np.linalg.norm(queries, axis=1), 1, atol=1e-5),
            "Queries",
        )
        summary = {}
        for phase, v in [("A", "original"), ("B", "degraded"), ("C", "original")]:
            details = {}
            durations = []
            errors = []
            positions = []
            stats = meta["variants"][v]
            path = out / v / ("index.npy" if m == "text" else "vis.npy")
            require(digest(path) == stats["sha256"], "Index")
            mat = np.load(path, allow_pickle=False).astype(float)
            ids = stats["entries"]
            if m == "text":
                index = read(out / v / "index.json")
                require(
                    digest(out / v / "index.json") == stats["index_manifest"]
                    and ids == [w["page"] for w in index["windows"]],
                    "Manifest",
                )
            require(
                len(mat) == len(ids) and set(ids) == set(ocr["manifest"]),
                "Index coverage",
            )
            sims = (queries @ mat.T) / np.outer(
                np.linalg.norm(queries, axis=1), np.linalg.norm(mat, axis=1)
            )
            for i, (k, q) in enumerate(qs.items()):
                r = a[phase, m, k]
                s = stats["rankings"][k]
                best = {
                    p: max(t for t, j in zip(sims[i], ids, strict=True) if j == p)
                    for p in set(ids)
                }
                order = sorted(best, key=lambda p: (-best[p], p))
                require(order == s["order"], "Rank mismatch")
                errors.append(float(np.max(abs(sims[i] - s["window_scores"]))))
                pos = order.index(gold[k]["page"]) + 1
                positions.append(pos)
                p = gold[k]["page"] if phase == "C" else order[0]
                ext = "png" if m == "vis" else "txt"
                require(
                    r["page"] == p
                    and r["sha256"] == ocr["pages"][v][p][ext]
                    and q in r["prompt"],
                    k,
                )
                require(
                    (r["visual_tokens"] > 0) == (m == "vis")
                    and (
                        m == "vis"
                        or (out / v / (p + ".txt")).read_text() in r["prompt"]
                    ),
                    "Modality",
                )
                require(
                    tok.decode(r["output_ids"], skip_special_tokens=True) == r["answer"]
                    and len(r["output_ids"]) <= 48,
                    k,
                )
                seconds = r["prepare_s"] + r["generate_s"]
                if phase != "C":
                    seconds += s["seconds"] + meta["query_s"][k]
                durations.append(seconds)
                exact = norm(r["answer"]) in {norm(t) for t in gold[k]["answers"]}
                details[k] = {
                    "page": p,
                    "answer": r["answer"],
                    "exact": exact,
                    "rank": pos if phase != "C" else None,
                    "seconds": seconds,
                }
            require(max(errors) < 1e-6, "Similarity discrepancy")
            summary[phase] = {
                "exact": sum(d["exact"] for d in details.values()),
                "median_s": statistics.median(durations),
                "details": details,
            }
            if phase != "C":
                summary[phase].update(
                    hits1=positions.count(1),
                    hits5=sum(x <= 5 for x in positions),
                    mrr10=statistics.mean(1 / x if x <= 10 else 0 for x in positions),
                    max_error=max(errors),
                )
            print(
                m, phase, summary[phase]["exact"], round(summary[phase]["median_s"], 3)
            )
        report["methods"][m] = summary
    report["repeats_equal"] = sum(
        a["A", m, k]["output_ids"] == a["C", m, k]["output_ids"]
        for m in ["vis", "text"]
        for k in qs
    )
    report["ended"] = sum(r["ended"] for r in a.values())
    save_json(out / "audit.json", report)


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
