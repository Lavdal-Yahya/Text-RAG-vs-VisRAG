"""Secondary paired intervals for the report, read-only on the frozen run."""

import argparse
import json
from pathlib import Path

from final_common import DATA, ROOT, digest, read, rows, verify_file
from final_metrics import boot


def analyze(out, *, published=False):
    for f in (DATA / "v2.sha256", out / "model-code.sha256"):
        verify_file(f)
    results = out / "results.sha256"
    if published:
        # The public repository omits only the review images in this manifest.
        verify_file(out / "campaign.sha256")
        for line in results.read_text().splitlines():
            sha, name = line.split(maxsplit=1)
            path = ROOT / name
            if path.parent == out / "review-pixels" and path.suffix == ".png":
                continue
            if digest(path) != sha:
                raise ValueError(f"Checksum mismatch: {name}")
    else:
        verify_file(results)
    gold = rows(DATA / "gold.jsonl")
    pages = read(DATA / "pages.json")
    support = read(out / "support.json")
    scores = read(out / "audit.json")["records"]
    summary = read(out / "summary.json")
    by_key = {}
    for s in scores:
        s["supported"] = int(bool(s["proof_key"] and support[s["proof_key"]]["ok"]))
        by_key[s["phase"], s["method"], s["id"]] = s
    report = {}
    for phase in "ABC":
        report[phase] = {}
        for metric in (["r1", "r5"] if phase != "C" else []) + ["exact", "supported"]:
            totals = [
                sum(by_key[phase, m, g["id"]][metric] for g in gold)
                for m in ["text", "vis"]
            ]
            diffs = [
                by_key[phase, "vis", g["id"]][metric]
                - by_key[phase, "text", g["id"]][metric]
                for g in gold
            ]
            ci = boot(gold, pages, diffs)
            stored = summary["vis_minus_text"][phase][metric]
            if metric == "exact" and ci != stored["ci95"]:
                raise ValueError("Primary interval mismatch")
            if abs(stored["delta_pp"] - 100 * sum(diffs) / len(diffs)) > 1e-8:
                raise ValueError("Contrast mismatch")
            report[phase][metric] = {
                "text_vis": totals,
                "delta_pp": stored["delta_pp"],
                "ci95": ci,
            }
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--published", action="store_true",
        help="Verify the published results without the local review images.",
    )
    args = parser.parse_args()
    print(json.dumps(analyze(ROOT / "runs/final-02", published=args.published), indent=2))
