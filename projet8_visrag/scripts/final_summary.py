"""Summaries from the sealed audit. All paired differences use the same questions."""

import sys
from pathlib import Path

import numpy as np
from final_common import DATA, METHODS, QUALITIES, check, read, rows
from final_metrics import boot, paired
from reader_fixture import save_json


def summarize(out):
    result = read(out / "audit.json")
    records = result["records"]
    gold = rows(DATA / "gold.jsonl")
    pages = read(DATA / "pages.json")
    proof = read(out / "support.json") if (out / "support.json").exists() else None
    candidates = sorted({r["proof_key"] for r in records if r["proof_key"]})
    if proof is not None:
        check(
            sorted(proof) == candidates
            and all(type(v["ok"]) == bool and v["reason"] for v in proof.values()),
            "review",
        )
        for r in records:
            r["supported"] = int(bool(r["proof_key"] and proof[r["proof_key"]]["ok"]))
    groups = {}
    contrasts = {}
    stress = {}
    costs = {}

    def select(phase, m):
        return sorted(
            [r for r in records if r["phase"] == phase and r["method"] == m],
            key=lambda r: r["id"],
        )

    def counts(rr):
        return {
            "n": len(rr),
            **{
                k: sum(r[k] for r in rr)
                for k in [
                    "r1",
                    "r5",
                    "r10",
                    "exact",
                    "supported",
                    "tol5",
                    "refusal",
                    "capped",
                ]
                if k in rr[0]
            },
            "errors": sum(bool(r["error"]) for r in rr),
            "mrr10": sum(r["mrr10"] for r in rr) / len(rr) if "r1" in rr[0] else None,
        }

    for phase in "ABC":
        left, right = (select(phase, m) for m in METHODS)
        check(
            [r["id"] for r in left]
            == [r["id"] for r in right]
            == [g["id"] for g in gold],
            "alignment",
        )
        comp = {}
        for key in ["exact", "r1", "r5", "supported"]:
            if key not in left[0]:
                continue
            comp[key] = paired([r[key] for r in left], [r[key] for r in right])
            if key == "exact":
                comp[key]["ci95"] = boot(
                    gold,
                    pages,
                    [b[key] - a[key] for a, b in zip(left, right, strict=True)],
                )
        if phase != "C":
            shared = [
                (a, b) for a, b in zip(left, right, strict=True) if a["r1"] and b["r1"]
            ]
            comp["shared_top1"] = {
                "n": len(shared),
                "text": sum(a["exact"] for a, b in shared),
                "vis": sum(b["exact"] for a, b in shared),
            }
        contrasts[phase] = comp
        for m, rr in zip(METHODS, [left, right], strict=True):
            s = counts(rr)
            for attr in ["type", "group"]:
                s[attr] = {
                    val: counts([r for r in rr if r[attr] == val])
                    for val in sorted({r[attr] for r in rr})
                }
            if phase != "C":
                check(s["r1"] <= s["r5"] <= s["r10"], "ranks")
                s["wrong_page_exact"] = [
                    r["id"] for r in rr if r["exact"] and not r["r1"]
                ]
            if proof is not None:
                check(s["supported"] <= s["exact"], "support")
            s["timing"] = {}
            for field in [
                "encode_s",
                "search_s",
                "prepare_s",
                "generate_s",
                "total_s",
                "input_tokens",
                "visual_tokens",
                "output_tokens",
            ]:
                vals = [r[field] for r in rr if field in r]
                if vals:
                    s["timing"][field] = dict(
                        zip(
                            ["min", "p50", "p95", "max"],
                            np.percentile(vals, [0, 50, 95, 100]).tolist(),
                            strict=True,
                        )
                    )
            groups[phase + "-" + m] = s
    for m in METHODS:
        a, b, c = [select(ph, m) for ph in "ABC"]
        stress[m] = {
            k: paired([r[k] for r in a], [r[k] for r in b])
            for k in ["r1", "r5", "exact", "supported"]
            if k in a[0]
        }
        stress[m]["missed_fixed_by_C"] = [
            r["id"]
            for r, u in zip(a, c, strict=True)
            if not r["r1"] and not r["exact"] and u["exact"]
        ]
        stress[m]["same_context_different_output"] = [
            r["id"]
            for r, u in zip(a, c, strict=True)
            if r["r1"] and r["answer"] != u["answer"]
        ]
        branch = read(out / m / "search.json")
        for v in QUALITIES:
            s = branch["variants"][v]
            ocr = result["ocr"][v]["seconds"] if m == "text" else 0
            cost = {
                "load_verify": branch["load_verify"],
                "index": s["index"],
                "search": s["search"],
                "vectors": len(s["entries"]),
                "bytes": s["bytes"],
                "encode": s["encode_s"],
                "write": s["write_s"],
                "ocr": ocr,
                "total": ocr + s["encode_s"] + s["write_s"],
                "aux_bytes": sum(
                    p.stat().st_size
                    for p in (out / v).iterdir()
                    if p.suffix in {".txt", ".tsv", ".json"}
                )
                if m == "text"
                else 0,
            }
            costs[v + "-" + m] = cost
    save_json(
        out / "summary.json",
        {
            "methods": groups,
            "vis_minus_text": contrasts,
            "B_minus_A": stress,
            "index": costs,
            "support_review": proof is not None,
            "campaign_s": read(out / "reader-C.json")["end_C"]
            - read(out / "machine.json")["start"],
        },
    )
    for key, s in groups.items():
        print(key, {k: v for k, v in s.items() if k not in ("group", "type", "timing")})
    print("Review contexts", len(candidates))


if __name__ == "__main__":
    summarize(Path(sys.argv[1]).resolve())
