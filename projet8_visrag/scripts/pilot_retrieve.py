"""Build and reload two independent pilot indexes from matching page rasters."""

import json
import resource
import sys
import time
from pathlib import Path

import numpy as np
import torch
from assets import ROOT, digest
from PIL import Image
from reader_fixture import save_json

QUESTIONS = ROOT / "data/pilot/questions.jsonl"
PREFIX = "Represent this query for retrieving relevant documents: "


def get_visual():
    from assets import MODEL, REPO, REV, verify
    from transformers import AutoModel, AutoTokenizer

    verify()
    sys.path.insert(0, str(REPO / "visrag_scripts/demo/visrag_pipeline"))
    from utils import encode

    tok = AutoTokenizer.from_pretrained(
        str(MODEL), local_files_only=True, trust_remote_code=True
    )
    m, info = AutoModel.from_pretrained(
        str(MODEL),
        local_files_only=True,
        trust_remote_code=True,
        torch_dtype=torch.bfloat16,
        attn_implementation="sdpa",
        low_cpu_mem_usage=True,
        output_loading_info=True,
    )
    if any(info.values()):
        raise RuntimeError(info)
    m.eval()
    for part in [m.llm.model, m.vpm, m.resampler]:
        part.to("cuda")
    assert [k for k, p in m.named_parameters() if not p.is_cuda] == [
        "llm.lm_head.weight"
    ]
    return lambda x: encode(m, tok, [x])[0], REV


def check(x, n, d):
    if (
        x.shape != (n, d)
        or not np.isfinite(x).all()
        or not np.allclose(np.linalg.norm(x, axis=1), 1, atol=1e-5)
    ):
        raise ValueError("Bad embedding matrix")


@torch.no_grad()
def run(out, method):
    if method not in ("vis", "text"):
        raise ValueError(method)
    meta = json.loads((out / "ocr.json").read_text())
    qs = [json.loads(s) for s in QUESTIONS.read_text().splitlines()]
    assert all(set(q) == {"id", "question"} for q in qs)
    (out / method).mkdir()
    torch.manual_seed(42)
    torch.cuda.reset_peak_memory_stats()
    t = time.perf_counter()
    if method == "vis":
        encode, rev = get_visual()
        query = lambda s: encode(PREFIX + s)
        dim = 2304
    else:
        from text_search import E5, build, load, verify

        rev = verify()["revision"]
        e5 = E5()
        query = e5.query
        dim = 384
    torch.cuda.synchronize()
    log = {
        "load_verify_s": time.perf_counter() - t,
        "code": digest(Path(__file__)),
        "qs_sha256": digest(QUESTIONS),
        "revision": rev,
        "method": method,
        "dim": dim,
        "variants": {},
        "prefix": PREFIX if method == "vis" else "query: ",
    }
    query("Quel est le nom du pays ?")
    vectors = []
    times = {}
    for q in qs:
        t = time.perf_counter()
        vectors.append(query(q["question"]))
        times[q["id"]] = time.perf_counter() - t
    qvec = np.stack(vectors)
    check(qvec, len(qs), dim)
    np.save(out / method / "queries.npy", qvec)
    log.update(query_s=times, queries=digest(out / method / "queries.npy"))
    for v, rows in meta["pages"].items():
        folder = out / v
        page_ids = sorted(rows)
        if method == "vis":
            vecs = []
            seconds = {}
            for p in page_ids:
                path = folder / (p + ".png")
                assert digest(path) == rows[p]["png"]
                t = time.perf_counter()
                with Image.open(path) as im:
                    vecs.append(encode(im.convert("RGB")))
                seconds[p] = time.perf_counter() - t
                print(v, p, round(seconds[p], 3))
            path = folder / "vis.npy"
            t = time.perf_counter()
            np.save(path, np.stack(vecs))
            stats = {
                "encode_s": sum(seconds.values()),
                "page_s": seconds,
                "write_s": time.perf_counter() - t,
            }
            matrix = np.load(path, allow_pickle=False)
            entries = page_ids
        else:
            path = folder / "index.npy"
            stats = build(e5, folder, rows)
            idx, matrix = load(folder, stats["index_manifest"])
            entries = [r["page"] for r in idx["windows"]]
        check(matrix, len(entries), dim)
        ranking = {}
        for q, vec in zip(qs, qvec, strict=True):
            t = time.perf_counter()
            sims = matrix @ vec
            scores = {
                p: max(
                    (float(s) for k, s in zip(entries, sims, strict=True) if k == p),
                    default=None,
                )
                for p in page_ids
            }
            order = sorted(
                page_ids, key=lambda k: (scores[k] is None, -(scores[k] or 0), k)
            )
            assert scores[order[0]] is not None
            ranking[q["id"]] = {
                "order": order,
                "scores": scores,
                "window_scores": sims.tolist(),
                "seconds": time.perf_counter() - t,
            }
        stats.update(
            entries=entries,
            rankings=ranking,
            bytes=path.stat().st_size,
            sha256=digest(path),
        )
        log["variants"][v] = stats
    log.update(
        peak_mib=torch.cuda.max_memory_allocated() / 2**20,
        reserved_mib=torch.cuda.max_memory_reserved() / 2**20,
        rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
    )
    save_json(out / method / "search.json", log)
    print(method, log["peak_mib"])


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2])
