"""Fixed decision rules, independent of generated answers."""

import re

import numpy as np
from final_common import check
from reader_eval import norm


def numeric(s, unit):
    # Decimal notation for percentages. Separators of thousands only for counts.
    s = norm(s)
    if unit == "%":
        if re.fullmatch(r"[+-]?\d+(?:[.,]\d+)?%", s):
            return float(s[:-1].replace(",", "."))
        return None
    suffixes = {
        "personnes": [
            "personnes",
            "étrangers",
            "filles",
            "migrants",
            "migrantsmasculins",
        ],
        "habitants": ["habitants"],
        "communes": ["communes"],
    }
    if unit not in suffixes:
        return None
    match = re.fullmatch(
        r"(\d+|\d{1,3}(?:[.,]\d{3})+)(" + "|".join(suffixes[unit]) + r")?", s
    )
    return int(match[1].replace(",", "").replace(".", "")) if match else None


def score(g, answer):
    strict = norm(answer) in {norm(s) for s in g["answers"]}
    a, b = (numeric(s, g["unit"]) for s in (answer, g["answers"][0]))
    soft = strict or (
        a is not None and b is not None and abs(a - b) <= 0.05 * abs(b) + 1e-12
    )
    return {"exact": int(strict), "tol5": int(soft)}


def retrieval(pos):
    return {
        **{f"r{k}": int(pos is not None and pos <= k) for k in [1, 5, 10]},
        "mrr10": 1 / pos if pos is not None and pos <= 10 else 0,
    }


def paired(a, b):
    check(len(a) == len(b) and len(a) > 0, "pairs")
    cells = [
        sum(x == i and y == j for x, y in zip(a, b, strict=True))
        for i, j in [(1, 1), (1, 0), (0, 1), (0, 0)]
    ]
    check(sum(cells) == len(a), "binary outcome")
    return dict(
        zip(["both", "first_only", "second_only", "neither"], cells, strict=True),
        delta_pp=100 * (sum(b) - sum(a)) / len(a),
    )


def boot(gold, pages, diffs):
    rng = np.random.default_rng(42)
    matrix = []
    for group in sorted({g["group"] for g in gold}):
        docs = {}
        for r, d in zip(gold, diffs, strict=True):
            if r["group"] == group:
                docs.setdefault(pages[r["page"]]["doc"], []).append(d)
        check(len(docs) == 5 and all(len(v) == 2 for v in docs.values()), "clusters")
        vals = np.array([sum(docs[k]) for k in sorted(docs)])
        matrix.append(vals[rng.integers(0, 5, (10000, 5))].sum(axis=1))
    return np.percentile(np.sum(matrix, axis=0) * 100 / 30, [2.5, 97.5]).tolist()


def tests():
    from final_retrieve import rank

    r = rank(["b", "c", "a"], ["a", "b", "a"], [0.1, 0.3, 0.3])
    check(
        r["order"] == ["a", "b", "c"] and r["scores"]["c"] is None and r["top"] == "a",
        "ties",
    )
    check(rank(["z"], [], [])["top"] is None, "empty")
    check(
        [retrieval(k)["r5"] for k in [1, 5, 6, None]] == [1, 1, 0, 0]
        and retrieval(6)["mrr10"] == 1 / 6
        and retrieval(None)["mrr10"] == 0,
        "ranks",
    )
    check(norm("١٠ ٢") == "102" and norm("٣,٢ %") == "3,2%", "Unicode")
    g = {"unit": "%", "answers": ["3,2 %", "3.2 %"]}
    check(
        score(g, "٣.٢%")["exact"]
        and not score(g, "3,2")["tol5"]
        and not score(g, "3,2 habitants")["tol5"]
        and score(g, "3.3%")["tol5"]
        and not score(g, "3.4%")["tol5"],
        "unit",
    )
    check(not score({"unit": "année", "answers": ["1994"]}, "1995")["tol5"], "year")
    check(
        numeric("3.374 habitants", "habitants") == 3374
        and numeric("3374 %", "habitants") is None,
        "counts",
    )
    check(paired([1, 0, 0], [1, 1, 0])["second_only"] == 1, "pairs")
    print("Offline tests passed")


if __name__ == "__main__":
    tests()
