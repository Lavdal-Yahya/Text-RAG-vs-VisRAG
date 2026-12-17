"""CPU-only replay of rankings, token and pixel verification, and paired scoring."""

import random
import sys
from pathlib import Path

import numpy as np
from assets import digest
from final_answer import CFG, SIZE, SYSTEM, fingerprint
from final_common import (
    DATA,
    METHODS,
    QUALITIES,
    QUESTIONS,
    check,
    read,
    rows,
    verify_file,
)
from final_metrics import retrieval, score
from ocr_check import read_regions
from PIL import Image
from reader_assets import LOCK, MODEL
from reader_eval import norm
from reader_fixture import save_json
from text_search import spans
from transformers import AutoProcessor


def rankings(out, pages, qs):
    branches = {}
    checks = {}
    for m in METHODS:
        b = read(out / m / "search.json")
        branches[m] = b
        check(
            b["order"] == [q["id"] for q in qs]
            and b["queries_sha"] == digest(QUESTIONS),
            "query order",
        )
        for v in QUALITIES:
            s = b["variants"][v]
            ids = s["entries"]
            if m == "text":
                meta = read(out / v / "index.json")
                check(sorted(meta["pages"]) == sorted(pages), "coverage")
                expected = [
                    (p, a, z)
                    for p, r in meta["pages"].items()
                    for a, z in spans(r["tokens"])
                ]
                check(
                    expected
                    == [(w["page"], w["start"], w["end"]) for w in meta["windows"]],
                    "spans",
                )
                check(
                    all(w["input_tokens"] <= 512 for w in meta["windows"]), "E5 limit"
                )
                check(ids == [w["page"] for w in meta["windows"]], "window pages")
                check(
                    all(
                        digest(out / v / (p + ".txt")) == r["sha256"]
                        for p, r in meta["pages"].items()
                    ),
                    "OCR sources",
                )
            else:
                check(ids == sorted(pages), "image manifest")
            mat = np.load(
                out / v / ("vis.npy" if m == "vis" else "index.npy"), allow_pickle=False
            )
            qmat = np.load(out / m / (v + ".npy"), allow_pickle=False)
            check(len(qmat) == 30 and len(mat) == len(ids), "vectors")
            for arr in [mat, qmat]:
                check(
                    np.allclose(np.linalg.norm(arr, axis=1), 1, rtol=0, atol=1e-5),
                    "norms",
                )
            a = qmat.astype("float64")
            x = mat.astype("float64")
            cosine = (a @ x.T) / np.outer(
                np.linalg.norm(a, axis=1), np.linalg.norm(x, axis=1)
            )
            flips = []
            error = 0
            for i, k in enumerate(b["order"]):
                record = s["rankings"][k]
                fp32 = mat @ qmat[i]
                check(
                    np.array_equal(fp32, record["window_scores"]), k + " dot products"
                )
                error = max(error, float(np.max(abs(cosine[i] - fp32))))
                for double, sims in enumerate((fp32, cosine[i])):
                    best = {
                        p: max(
                            (
                                float(val)
                                for key, val in zip(ids, sims, strict=True)
                                if key == p
                            ),
                            default=-np.inf,
                        )
                        for p in pages
                    }
                    order = sorted(best, key=lambda p: (-best[p], p))
                    if not double:
                        check(
                            order == record["order"] and record["top"] == order[0],
                            k + " ranking",
                        )
                        check(
                            all(
                                record["scores"][p]
                                == (None if best[p] == -np.inf else best[p])
                                for p in pages
                            ),
                            "scores",
                        )
                    elif order != record["order"]:
                        flips.append(
                            {
                                "id": k,
                                "first_difference": next(
                                    j + 1
                                    for j, (x1, x2) in enumerate(
                                        zip(order, record["order"], strict=True)
                                    )
                                    if x1 != x2
                                ),
                            }
                        )
            check(error < 1e-5, "float64 cosine")
            checks[m + "_" + v] = {
                "max_difference": error,
                "float64_rank_changes": flips,
            }
    return branches, checks


def replay(proc, r, src, question, folder):
    visual = r["method"] == "vis"
    doc = (
        {"type": "image"}
        if visual
        else {"type": "text", "text": "Page :\n" + src.read_text()}
    )
    msg = [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": [doc, {"type": "text", "text": "\nQuestion : " + question}],
        },
    ]
    prompt = proc.apply_chat_template(msg, tokenize=False, add_generation_prompt=True)
    check(prompt == r["prompt"], "prompt")
    images = None
    if visual:
        with Image.open(src) as im:
            images = [im.convert("RGB")]
    data = proc(text=[prompt], images=images, return_tensors="pt", truncation=False)
    check(
        fingerprint(data.input_ids) == r["input_hash"]
        and data.input_ids.shape[1] == r["input_tokens"],
        "input tokens",
    )
    check(
        0 < len(r["output_ids"]) <= 48
        and proc.tokenizer.decode(
            r["output_ids"],
            skip_special_tokens=True,
            clean_up_tokenization_spaces=False,
        )
        == r["answer"],
        "decoded response",
    )
    if visual:
        check(
            fingerprint(data.pixel_values) == r["pixel_hash"]
            and data.image_grid_thw.tolist() == r["grid"],
            "pixels",
        )
        _, h, w = r["grid"][0]
        check(r["visual_tokens"] == h * w // 4, "grid")
        path = folder / (src.parent.name + "-" + src.name)
        if not path.exists():
            # Invert Qwen patch layout to inspect precisely the resolution delivered.
            rgb = (
                data.pixel_values.numpy()
                .reshape(h // 2, w // 2, 2, 2, 3, 2, 14, 14)[:, :, :, :, :, 0, :, :]
                .transpose(0, 2, 5, 1, 3, 6, 4)
                .reshape(h * 14, w * 14, 3)
            )
            ip = proc.image_processor
            raw = (rgb * np.array(ip.image_std) + np.array(ip.image_mean)) * 255
            Image.fromarray(raw.round().clip(0, 255).astype("uint8")).save(path)
    else:
        check(r["pixel_hash"] is None and r["visual_tokens"] == 0, "text only")


def ocr_scores(out, gold):
    ocr = read(out / "ocr.json")
    result = {}
    for v in QUALITIES:
        zones = []
        for g in gold:
            tsv = out / v / (g["page"] + ".tsv")
            zones.extend(
                read_regions(tsv, [(g["id"], box, s) for box, s in g["zones"]])
            )
        check(len(zones) == 60, "zones")
        edits = sum(z["edits"] for z in zones)
        n = sum(z["characters"] for z in zones)
        result[v] = {
            "edits": edits,
            "characters": n,
            "cer": edits / n,
            "empty": sum(not z["observed"] for z in zones),
            "seconds": sum(r["seconds"] for r in ocr["pages"][v].values()),
            "zones": zones,
        }
    return result


def audit(out):
    for f in [
        "prepare",
        "pixels-ocr",
        "model-code",
        "text-index",
        "vis-index",
        "AB",
        "C",
    ]:
        verify_file(out / (f + ".sha256"))
    verify_file(DATA / "v2.sha256")
    pages = read(DATA / "pages.json")
    gold = rows(DATA / "gold.jsonl")
    gs = {g["id"]: g for g in gold}
    qs = rows(QUESTIONS)
    random.Random(42).shuffle(qs)
    check(len(qs) == len(gs) == 30 and len(pages) == 45, "split")
    ocr = read(out / "ocr.json")
    for v in QUALITIES:
        check(sorted(ocr["pages"][v]) == sorted(pages), "corpus")
        for p, r in pages.items():
            for ext in ["png", "txt", "tsv"]:
                h = digest(out / v / (p + "." + ext))
                check(
                    ocr["pages"][v][p][ext] == h and (ext != "png" or r[v] == h),
                    "media",
                )
    branches, checks = rankings(out, pages, qs)
    reader = read(out / "reader-C.json")
    check(
        reader["config"] == CFG
        and reader["image_size"] == SIZE
        and reader["system"] == SYSTEM
        and reader["revision"] == LOCK["revision"],
        "reader",
    )
    check(reader["end_AB"] < reader["end_C"], "seals")
    proc = AutoProcessor.from_pretrained(str(MODEL), local_files_only=True)
    proc.image_processor.size = SIZE.copy()
    folder = out / "review-pixels"
    folder.mkdir(exist_ok=True)
    records = []
    for part in ["AB", "C"]:
        path = out / ("generations-" + part + ".jsonl")
        check(digest(path) == reader[part], "freeze")
        raw = rows(path)
        plan = [
            (phase, q, m)
            for phase in part
            for i, q in enumerate(qs)
            for m in (METHODS if (i + (phase == "B")) % 2 == 0 else METHODS[::-1])
        ]
        for (phase, q, m), r in zip(plan, raw, strict=True):
            k = q["id"]
            check((phase, k, m) == (r["phase"], r["id"], r["method"]), "alternation")
            v = QUALITIES[int(phase == "B")]
            g = gs[k]
            s = branches[m]["variants"][v]["rankings"][k]
            p = g["page"] if phase == "C" else s["top"]
            check(p == r["page"], "routing")
            if "error" not in r:
                path = out / v / (p + (".png" if m == "vis" else ".txt"))
                check(
                    r["sha256"] == digest(path)
                    and r["input_tokens"] + 48 <= reader["context_limit"],
                    "context",
                )
                replay(proc, r, path, q["question"], folder)
            pos = (
                None
                if phase == "C" or s["scores"][g["page"]] is None
                else s["order"].index(g["page"]) + 1
            )
            d = {key: r[key] for key in ["id", "phase", "method", "page", "answer"]}
            d.update(
                target=g["page"],
                expected=g["answers"][0],
                group=g["group"],
                type=g["type"],
                rank=pos,
                **score(g, r["answer"]),
                refusal=int(norm(r["answer"]) == norm("INSUFFISANT")),
                error=r.get("error"),
                capped=not r.get("ended", True),
            )
            if phase != "C":
                d.update(
                    **retrieval(pos), encode_s=s["encode_s"], search_s=s["search_s"]
                )
            if "error" not in r:
                d.update(
                    {
                        a: r[a]
                        for a in [
                            "prepare_s",
                            "generate_s",
                            "input_tokens",
                            "visual_tokens",
                        ]
                    }
                )
                d["output_tokens"] = len(r["output_ids"])
                d["total_s"] = sum(
                    d.get(a, 0)
                    for a in ["prepare_s", "generate_s", "encode_s", "search_s"]
                )
            d["proof_key"] = (
                k + "-" + m + "-" + v if d["exact"] and p == g["page"] else None
            )
            records.append(d)
        print("Verified", part, len(raw))
    check(len(records) == 180, "records")
    save_json(
        out / "audit.json",
        {"checks": checks, "ocr": ocr_scores(out, gold), "records": records},
    )
    print("Replay OK", checks)


if __name__ == "__main__":
    audit(Path(sys.argv[1]).resolve())
