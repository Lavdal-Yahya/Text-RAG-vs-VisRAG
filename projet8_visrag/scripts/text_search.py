"""Exact page retrieval with the local, pinned multilingual E5. Run build and search separately."""

import argparse
import json
import platform
import resource
import time
from pathlib import Path

import numpy as np
import torch
import transformers
from assets import ROOT, digest
from reader_fixture import save_json
from torch.nn import functional as F
from transformers import AutoModel, AutoTokenizer

LOCK = ROOT / "references/e5.lock.json"
MODEL = ROOT.parents[1] / "TP/homework3/model"
QUESTIONS = ROOT / "references/text_check/questions.json"
WIDTH, OVERLAP, DIM = 448, 64, 384


def read(p):
    return json.loads(p.read_text())


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def verify():
    lock = read(LOCK)
    for spec in lock["files"]:
        path = MODEL / spec["name"]
        check(
            path.stat().st_size == spec["size"]
            and digest(path, spec["kind"] == "git-blob") == spec["hash"],
            path,
        )
    return lock


def spans(n):
    start = 0
    while start < n:
        end = min(n, start + WIDTH)
        yield start, end
        if end == n:
            break
        start = end - OVERLAP


def verify_vectors(a, n):
    check(
        a.shape == (n, DIM) and a.dtype == np.float32 and np.isfinite(a).all(),
        "Invalid embeddings",
    )
    check(
        np.allclose(np.linalg.norm(a, axis=1), 1, rtol=0, atol=1e-5),
        "Non-unit embeddings",
    )


def rank(pages, windows, scores):
    check(len(windows) == len(scores), "Incorrect score count")
    best = {p: None for p in pages}
    for i, (w, s) in enumerate(zip(windows, scores, strict=True)):
        p = w["page"]
        check(np.isfinite(s), "Invalid similarity")
        if best[p] is None or s > best[p]["score"]:
            best[p] = {"score": float(s), "window": i}
    ranked = [
        dict(page=p, **(b if b else {"score": None, "window": None}))
        for p, b in best.items()
    ]
    return sorted(
        ranked, key=lambda r: (r["score"] is None, -(r["score"] or 0), r["page"])
    )


def top(ranking):
    return ranking[0]["page"] if ranking and ranking[0]["score"] is not None else None


class E5:
    def __init__(self):
        self.tok = AutoTokenizer.from_pretrained(str(MODEL), local_files_only=True)
        model, info = AutoModel.from_pretrained(
            str(MODEL),
            local_files_only=True,
            dtype=torch.float32,
            output_loading_info=True,
        )
        check(not any(info.values()), str(info))
        self.model = model.eval().to("cuda")
        check(all(p.is_cuda for p in model.parameters()), "Device")
        check(
            model.config.max_position_embeddings == 512
            and model.config.hidden_size == DIM,
            "Architecture",
        )
        self.prefix = self.tok("passage:", add_special_tokens=False).input_ids
        self.bos, self.eos = self.tok.bos_token_id, self.tok.eos_token_id

    def chunks(self, text):
        if not text.strip():
            return [], []
        content = self.tok(
            text, add_special_tokens=False, truncation=False, verbose=False
        ).input_ids
        check(
            [self.bos, *self.prefix, *content, self.eos]
            == self.tok("passage: " + text, truncation=False, verbose=False).input_ids,
            "Prefix tokenization",
        )
        return content, [
            (a, b, [self.bos, *self.prefix, *content[a:b], self.eos])
            for a, b in spans(len(content))
        ]

    def embed(self, ids):
        check(0 < len(ids) <= 512, "Token budget exceeded")
        x = torch.tensor([ids], device="cuda")
        mask = torch.ones_like(x)
        hidden = self.model(input_ids=x, attention_mask=mask).last_hidden_state
        pooled = hidden.masked_fill(~mask[..., None].bool(), 0).sum(1) / mask.sum(
            1, keepdim=True
        )
        return F.normalize(pooled, dim=1)[0].cpu().numpy()

    def query(self, text):
        check(text.strip(), "Empty question")
        return self.embed(self.tok("query: " + text, truncation=False).input_ids)

    def validate(self):
        # Direct, padded model-card computation vs single examples, in both languages.
        strings = [
            "query: Où est la gare ?",
            "passage: تنطلق الحافلة من المحطة في الصباح الباكر.",
        ]
        batch = self.tok(strings, padding=True, return_tensors="pt").to("cuda")
        h = self.model(**batch).last_hidden_state
        mask = batch.attention_mask[..., None]
        ref = F.normalize((h * mask).sum(1) / mask.sum(1), dim=1).cpu().numpy()
        x = np.stack(
            [
                self.query(strings[0][7:]),
                self.embed(self.chunks(strings[1][9:])[1][0][2]),
            ]
        )
        delta = float(abs(x - ref).max())
        check(delta < 1e-5, "Reference pooling discrepancy")
        return delta


def build(model, folder, inputs):
    start = time.perf_counter()
    windows = []
    vectors = []
    pages = {}
    for page, src in inputs.items():
        t = time.perf_counter()
        path = folder / (page + ".txt")
        check(digest(path) == src["txt"], "OCR hash")
        tokens, chunks = model.chunks(path.read_text())
        for a, b, ids in chunks:
            vectors.append(model.embed(ids))
            windows.append(
                {"page": page, "start": a, "end": b, "input_tokens": len(ids)}
            )
        pages[page] = {
            "sha256": src["txt"],
            "tokens": len(tokens),
            "windows": len(chunks),
            "status": "indexed" if chunks else "empty_ocr",
            "seconds": time.perf_counter() - t,
        }
    matrix = np.stack(vectors) if vectors else np.empty((0, DIM), dtype=np.float32)
    verify_vectors(matrix, len(windows))
    elapsed = time.perf_counter() - start
    t = time.perf_counter()
    np.save(folder / "index.npy", matrix, allow_pickle=False)
    save_json(
        folder / "index.json",
        {
            "pages": pages,
            "windows": windows,
            "index_sha256": digest(folder / "index.npy"),
            "lock": digest(LOCK),
            "width": WIDTH,
            "overlap": OVERLAP,
        },
    )
    return {
        "windows": len(windows),
        "encode_s": elapsed,
        "write_s": time.perf_counter() - t,
        "bytes": (folder / "index.npy").stat().st_size,
        "index_manifest": digest(folder / "index.json"),
    }


def load(folder, manifest):
    check(digest(folder / "index.json") == manifest, "Index manifest hash")
    meta = read(folder / "index.json")
    check(
        meta["lock"] == digest(LOCK)
        and (meta["width"], meta["overlap"]) == (WIDTH, OVERLAP),
        "Incompatible index",
    )
    check(meta["index_sha256"] == digest(folder / "index.npy"), "Index hash")
    mat = np.load(folder / "index.npy", allow_pickle=False)
    verify_vectors(mat, len(meta["windows"]))
    for p, row in meta["pages"].items():
        check(row["sha256"] == digest(folder / (p + ".txt")), "Changed page")
    return meta, mat


def search(folder, manifest, queries):
    start = time.perf_counter()
    meta, matrix = load(folder, manifest)
    elapsed = time.perf_counter() - start
    results = {}
    for name, q in queries.items():
        t = time.perf_counter()
        scores = matrix @ q
        order = rank(meta["pages"], meta["windows"], scores)
        results[name] = {
            "top": top(order),
            "ranking": order,
            "window_scores": scores.tolist(),
            "search_s": time.perf_counter() - t,
        }
    save_json(folder / "ranking.json", results)
    print(folder, [r["top"] for r in results.values()])
    return {"reload_s": elapsed, "sha256": digest(folder / "ranking.json")}


@torch.inference_mode()
def main(out, stage):
    dest = out / (stage + ".json")
    artifacts = ("index.npy", "index.json") if stage == "build" else ("ranking.json",)
    check(
        not dest.exists()
        and not any(
            (out / v / f).exists() for v in ("original", "degraded") for f in artifacts
        ),
        "Refuse overwrite",
    )
    lock = verify()
    torch.manual_seed(42)
    torch.cuda.reset_peak_memory_stats()
    torch.cuda.synchronize()
    start = time.perf_counter()
    model = E5()
    torch.cuda.synchronize()
    log = {
        "stage": stage,
        "load_s": time.perf_counter() - start,
        "revision": lock["revision"],
        "verified_files": len(lock["files"]),
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "python": platform.python_version(),
        "gpu": torch.cuda.get_device_name(),
        "dtype": str(model.model.dtype),
        "cuda": torch.version.cuda,
        "params": sum(p.numel() for p in model.model.parameters()),
        "code": digest(Path(__file__)),
        "reference_max_error": model.validate(),
        "variants": {},
    }
    if stage == "build":
        for v, inputs in read(out / "ocr.json")["pages"].items():
            log["variants"][v] = build(model, out / v, inputs)
    else:
        meta = read(out / "build.json")
        check(
            meta["code"] == log["code"] and meta["revision"] == lock["revision"],
            "Version mismatch",
        )
        queries = {}
        log["query_s"] = {}
        for name, text in read(QUESTIONS).items():
            t = time.perf_counter()
            queries[name] = model.query(text)
            log["query_s"][name] = time.perf_counter() - t
        a = np.stack(list(queries.values()))
        verify_vectors(a, len(queries))
        np.save(out / "queries.npy", a, allow_pickle=False)
        log.update(
            question_hash=digest(QUESTIONS),
            ids=list(queries),
            query_hash=digest(out / "queries.npy"),
        )
        for v, r in meta["variants"].items():
            log["variants"][v] = search(out / v, r["index_manifest"], queries)
    log.update(
        peak_allocated_mib=torch.cuda.max_memory_allocated() / 2**20,
        peak_reserved_mib=torch.cuda.max_memory_reserved() / 2**20,
        peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
    )
    save_json(dest, log)
    print(stage, log["peak_allocated_mib"], log["reference_max_error"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["build", "search"])
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.out, args.stage)
