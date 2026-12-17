"""Read labels only after generation. Recompute all cosines and rankings in CPU float64."""

import argparse
import itertools
import statistics
from pathlib import Path

import numpy as np
from assets import digest
from reader_assets import MODEL
from reader_eval import norm
from reader_fixture import save_json
from text_search import QUESTIONS, check, load, rank, read, spans, top, verify_vectors
from tokenizers import Tokenizer

GOLD = QUESTIONS.with_name("gold.json")


def metrics(ranks):
    return {
        "n": len(ranks),
        "hits": {k: sum(r is not None and r <= k for r in ranks) for k in (1, 5, 10)},
        "mrr10": statistics.mean(1 / r if r and r <= 10 else 0 for r in ranks),
    }


def tests():
    check(metrics([1, 5, 6, None])["hits"] == {1: 1, 5: 2, 10: 3}, "Recall boundary")
    check(metrics([10, 11, None])["mrr10"] == 0.1 / 3, "MRR cutoff")
    order = rank(
        ["c", "b", "a", "x"],
        [{"page": k} for k in "baba" + "c"],
        [0.5, 0.6, 0.6, 0.1, -0.4],
    )
    check(
        [x["page"] for x in order] == list("abcx")
        and order[0]["window"] == 1
        and order[1]["window"] == 2,
        "Tie or duplicate",
    )
    check(top(rank(["a", "b"], [], [])) is None, "All blank")
    check(
        list(spans(0)) == []
        and list(spans(448)) == [(0, 448)]
        and list(spans(449)) == [(0, 448), (384, 449)],
        "Window boundary",
    )
    check(
        norm("٢٥") == norm("25")
        and norm("75 MRU") != norm("75 EUR")
        and norm("7.5") != norm("75"),
        "Units or digits",
    )


def audit(out, tok):
    gold = read(GOLD)
    qs = read(QUESTIONS)
    s = read(out / "search.json")
    b = read(out / "build.json")
    a = read(out / "answers.json")
    ocr = read(out / "ocr.json")
    check(
        set(qs) == set(gold)
        and list(qs) == s["ids"]
        and digest(QUESTIONS) == s["question_hash"],
        "Questions",
    )
    check(digest(out / "queries.npy") == s["query_hash"], "Query hash")
    queries = np.load(out / "queries.npy", allow_pickle=False)
    verify_vectors(queries, len(qs))
    result = {
        "questions_sha256": digest(QUESTIONS),
        "gold_sha256": digest(GOLD),
        "code": digest(Path(__file__)),
        "variants": {},
    }
    traces = {}
    for variant in ("original", "degraded"):
        folder = out / variant
        idx, x = load(folder, b["variants"][variant]["index_manifest"])
        check(
            digest(folder / "ranking.json") == s["variants"][variant]["sha256"],
            "Ranking hash",
        )
        rankings = read(folder / "ranking.json")
        answers = a["variants"][variant]
        check(set(answers) == set(qs) == set(rankings), "Coverage")
        for p, src in ocr["pages"][variant].items():
            for ext in ["png", "txt", "tsv"]:
                check(digest(folder / (p + "." + ext)) == src[ext], "Source mismatch")
        windows = idx["windows"]
        pages = idx["pages"]
        check(
            set(pages) == {f"p{i}" for i in range(1, 9)} == set(ocr["pages"][variant]),
            "Pages",
        )
        check(
            pages["p8"]["status"] == "empty_ocr" and pages["p8"]["windows"] == 0,
            "Blank missing",
        )
        for p, row in pages.items():
            ww = [w for w in windows if w["page"] == p]
            check(
                len(ww) == row["windows"]
                and all(
                    w["end"] - w["start"] + 4 == w["input_tokens"] <= 512 for w in ww
                ),
                "Window sizes",
            )
            if ww:
                check(
                    ww[0]["start"] == 0
                    and ww[-1]["end"] == row["tokens"]
                    and all(
                        left["end"] - right["start"] == 64
                        for left, right in itertools.pairwise(ww)
                    ),
                    "Window coverage",
                )
        check(
            pages["p6"]["tokens"] > 512 and pages["p6"]["windows"] >= 2,
            "Missing long page",
        )
        x = x.astype(float)
        q = queries.astype(float)
        sims = (q @ x.T) / np.outer(
            np.linalg.norm(q, axis=1), np.linalg.norm(x, axis=1)
        )
        errors = []
        ranks = []
        outcomes = {}
        latency = []
        for i, name in enumerate(s["ids"]):
            data = rankings[name]
            ans = answers[name]
            errors.append(float(np.max(abs(sims[i] - data["window_scores"]))))
            best = {}
            for j in np.argsort(-sims[i], kind="stable"):
                best.setdefault(windows[j]["page"], int(j))
            expected = sorted(
                pages,
                key=lambda p: (-sims[i, best[p]] if p in best else float("inf"), p),
            )
            check(expected == [r["page"] for r in data["ranking"]], "Ranking " + name)
            for r in data["ranking"]:
                j = best.get(r["page"])
                check(
                    j == r["window"]
                    and (
                        r["score"] is None
                        if j is None
                        else abs(r["score"] - sims[i, j]) < 1e-6
                    ),
                    "Page score",
                )
            p = expected[0]
            check(
                ans["page"] == p == data["top"] and ans["question"] == qs[name],
                "Wrong context",
            )
            path = folder / (p + ".txt")
            raw = path.read_text()
            check(
                digest(path) == ans["sha256"]
                and "Page :\n" + raw + "\nQuestion : " + qs[name] in ans["prompt"],
                "Full context",
            )
            check(
                tok.decode(ans["output_ids"], skip_special_tokens=True) == ans["answer"]
                and 0 < len(ans["output_ids"]) <= 48,
                "Decoded tokens",
            )
            target, refs = gold[name]
            pos = expected.index(target) + 1 if target in best else None
            if target is not None:
                ranks.append(pos)
            outcomes[name] = {
                "reference": target,
                "rank": pos,
                "page": p,
                "answer": ans["answer"],
                "exact": norm(ans["answer"]) in {norm(t) for t in refs},
            }
            traces[variant, name] = (
                data["ranking"],
                data["window_scores"],
                ans["sha256"],
                ans["prompt"],
                ans["output_ids"],
            )
            latency.append(
                s["query_s"][name]
                + data["search_s"]
                + ans["prepare_s"]
                + ans["generate_s"]
            )
        check(max(errors) < 1e-6, "Cosine error")
        report = metrics(ranks)
        report.update(
            max_error=max(errors),
            answers_exact=sum(v["exact"] for v in outcomes.values() if v["reference"]),
            refusals=sum(v["exact"] for v in outcomes.values() if not v["reference"]),
            ended=sum(r["ended"] for r in answers.values()),
            ocr_total_s=sum(item["ocr_s"] for item in ocr["pages"][variant].values()),
            median_estimated_s=statistics.median(latency),
            details=outcomes,
        )
        print(out, variant, {k: v for k, v in report.items() if k != "details"})
        result["variants"][variant] = report
    save_json(out / "audit.json", result)
    return traces


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("--repeat", type=Path)
    args = parser.parse_args()
    tests()
    tokenizer = Tokenizer.from_file(str(MODEL / "tokenizer.json"))
    trace = audit(args.run, tokenizer)
    if args.repeat:
        repeat = audit(args.repeat, tokenizer)
        check(trace == repeat, "Different traces")
        paths = ["queries.npy"] + [
            str(p.relative_to(args.run))
            for v in ["original", "degraded"]
            for p in (args.run / v).iterdir()
            if p.suffix in (".png", ".txt", ".tsv", ".npy")
        ]
        for name in paths:
            check(digest(args.run / name) == digest(args.repeat / name), name)
        print(
            "Identical files:",
            len(paths),
            "Identical rankings, prompts and generations:",
            len(trace),
        )
