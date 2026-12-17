"""One model at a time. Both indexes are built and reloaded from disk."""

import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
import transformers
from assets import ROOT, digest
from final_common import (
    METHODS,
    QUALITIES,
    QUESTIONS,
    Measure,
    check,
    freeze,
    read,
    rows,
    verify_file,
)
from PIL import Image
from pilot_retrieve import PREFIX, get_visual
from pilot_retrieve import check as vectors
from reader_fixture import save_json


def rank(pages, entries, sims):
    best = dict.fromkeys(pages)
    for k, s in zip(entries, sims, strict=True):
        if best[k] is None or s > best[k]:
            best[k] = float(s)
    order = sorted(pages, key=lambda k: (best[k] is None, -(best[k] or 0), k))
    return {
        "order": order,
        "scores": best,
        "top": order[0] if best[order[0]] is not None else None,
    }


def visual_build(folder, pages, encode):
    outputs = []
    seconds = {}
    for k in pages:
        start = time.perf_counter()
        with Image.open(folder / (k + ".png")) as im:
            outputs.append(encode(im.convert("RGB")))
        torch.cuda.synchronize()
        seconds[k] = time.perf_counter() - start
        print(folder.name, k, round(seconds[k], 3))
    mat = np.stack(outputs)
    start = time.perf_counter()
    np.save(folder / "vis.npy", mat, allow_pickle=False)
    return {
        "page_s": seconds,
        "encode_s": sum(seconds.values()),
        "write_s": time.perf_counter() - start,
    }


@torch.no_grad()
def main(out, method):
    verify_file(out / "model-code.sha256")
    verify_file(out / "pixels-ocr.sha256")
    check(method in METHODS, "method")
    qs = rows(QUESTIONS)
    check(len(qs) == 30 and all(set(q) == {"id", "question"} for q in qs), "queries")
    random.Random(42).shuffle(qs)
    dest = out / method
    dest.mkdir()
    torch.manual_seed(42)
    vis = method == "vis"
    dim = 2304 if vis else 384
    with Measure() as cold:
        if vis:
            encode, rev = get_visual()

            def query(s):
                return encode(PREFIX + s)
        else:
            from text_search import E5, build, load, verify

            rev = verify()["revision"]
            e5 = E5()
            query = e5.query
    log = {
        "method": method,
        "revision": rev,
        "load_verify": cold.stats,
        "transformers": transformers.__version__,
        "torch": torch.__version__,
        "queries_sha": digest(QUESTIONS),
        "order": [q["id"] for q in qs],
        "variants": {},
        "prefix": PREFIX if vis else "query: ",
    }
    with Measure() as warm:
        query("Quel est le nom du pays ?")
        if vis:
            with Image.open(ROOT / "runs/ocr-02/pages/p1.png") as im:
                encode(im.convert("RGB"))
        else:
            for _, _, ids in e5.chunks((out / "warm.txt").read_text())[1]:
                e5.embed(ids)
    log["warm"] = warm.stats
    files = []
    for v in QUALITIES:
        folder = out / v
        data = read(out / "ocr.json")["pages"][v]
        pages = sorted(data)
        check(len(pages) == 45, "pages")
        with Measure() as idx:
            if vis:
                stats = visual_build(folder, pages, encode)
                path = folder / "vis.npy"
            else:
                stats = build(e5, folder, data)
                files.append(folder / "index.json")
                path = folder / "index.npy"
        with Measure() as reload:
            if vis:
                entries = pages
                mat = np.load(path, allow_pickle=False)
            else:
                meta, mat = load(folder, stats["index_manifest"])
                entries = [w["page"] for w in meta["windows"]]
                check(sorted(meta["pages"]) == pages, "page manifest")
            vectors(mat, len(entries), dim)
        files.append(path)
        rankings = {}
        qvectors = []
        with Measure() as search:
            for q in qs:
                torch.cuda.synchronize()
                start = time.perf_counter()
                vec = query(q["question"])
                torch.cuda.synchronize()
                t = time.perf_counter()
                sims = mat @ vec
                ranking = rank(pages, entries, sims)
                dt = time.perf_counter() - t
                ranking.update(
                    encode_s=t - start, search_s=dt, window_scores=sims.tolist()
                )
                rankings[q["id"]] = ranking
                qvectors.append(vec)
        qmat = np.stack(qvectors)
        vectors(qmat, 30, dim)
        qpath = dest / (v + ".npy")
        np.save(qpath, qmat, allow_pickle=False)
        files.append(qpath)
        stats.update(
            entries=entries,
            index=idx.stats,
            reload=reload.stats,
            search=search.stats,
            rankings=rankings,
            bytes=path.stat().st_size,
            sha256=digest(path),
            query_hash=digest(qpath),
        )
        log["variants"][v] = stats
        print(v, method, len(entries), idx.stats, search.stats)
    save_json(dest / "search.json", log)
    freeze(out, method + "-index.sha256", files + [dest / "search.json"])


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2])
