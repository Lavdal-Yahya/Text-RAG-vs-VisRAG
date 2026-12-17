"""Paired pilot settings. Reference routing is permitted only after the AB seal."""

import hashlib
import json
import os
import random
import sys
import time
import traceback
from pathlib import Path

import torch
import transformers
from assets import ROOT, digest
from final_common import (
    DATA,
    METHODS,
    QUESTIONS,
    Measure,
    check,
    freeze,
    read,
    rows,
    verify_file,
)
from reader_assets import LOCK, MODEL, verify
from reader_check import SYSTEM, make_input
from reader_fixture import save_json
from transformers import AutoProcessor, Qwen2VLForConditionalGeneration

CFG = {
    "max_new_tokens": 48,
    "do_sample": False,
    "num_beams": 1,
    "temperature": 1.0,
    "top_p": 1.0,
    "top_k": 50,
}
SIZE = {"shortest_edge": 256 * 28**2, "longest_edge": 1280 * 28**2}


def fingerprint(t):
    return hashlib.sha256(t.detach().cpu().numpy().tobytes()).hexdigest()


def load():
    proc = AutoProcessor.from_pretrained(str(MODEL), local_files_only=True)
    proc.image_processor.size = SIZE.copy()
    model, info = Qwen2VLForConditionalGeneration.from_pretrained(
        str(MODEL),
        local_files_only=True,
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
        output_loading_info=True,
    )
    check(not any(info.values()), str(info))
    return proc, model.eval().to("cuda")


def infer(proc, model, path, q, method):
    torch.cuda.synchronize()
    start = time.perf_counter()
    prompt, data = make_input(proc, path, q, "image" if method == "vis" else "ocr")
    length = data.input_ids.shape[1]
    vis = int((data.input_ids == model.config.image_token_id).sum())
    check(
        (vis > 0) == (method == "vis")
        and length + 48 <= model.config.text_config.max_position_embeddings,
        "budget",
    )
    torch.cuda.synchronize()
    gen = time.perf_counter()
    ids = model.generate(**data, **CFG)[0, length:].tolist()
    answer = proc.tokenizer.decode(
        ids, skip_special_tokens=True, clean_up_tokenization_spaces=False
    )
    torch.cuda.synchronize()
    duration = time.perf_counter() - gen
    check(method == "vis" or path.read_text() in prompt, "missing OCR")
    return dict(
        prepare_s=gen - start,
        generate_s=duration,
        input_tokens=length,
        visual_tokens=vis,
        prompt=prompt,
        output_ids=ids,
        answer=answer,
        ended=ids[-1] in model.generation_config.eos_token_id,
        input_hash=fingerprint(data.input_ids),
        pixel_hash=fingerprint(data.pixel_values) if vis else None,
        grid=data.image_grid_thw.tolist() if vis else None,
    )


@torch.inference_mode()
def main(out):
    for f in ["model-code", "pixels-ocr", "text-index", "vis-index"]:
        verify_file(out / (f + ".sha256"))
    qs = rows(QUESTIONS)
    random.Random(42).shuffle(qs)
    pages = read(out / "ocr.json")["pages"]
    branches = {m: read(out / m / "search.json") for m in METHODS}
    check(
        all(
            b["queries_sha"] == digest(QUESTIONS)
            and b["order"] == [q["id"] for q in qs]
            for b in branches.values()
        ),
        "queries",
    )
    transformers.set_seed(42)
    with Measure() as cold:
        verify()
        proc, model = load()
    log = dict(
        revision=LOCK["revision"],
        seed=42,
        config=CFG,
        system=SYSTEM,
        image_size=SIZE,
        context_limit=model.config.text_config.max_position_embeddings,
        load_verify=cold.stats,
        torch=torch.__version__,
        transformers=transformers.__version__,
        phases={},
    )
    with Measure() as warm:
        for m, src in [("text", "ocr/p1.txt"), ("vis", "pages/p1.png")]:
            infer(proc, model, ROOT / "runs/ocr-02" / src, "Quel est le titre ?", m)
    log["warm"] = warm.stats
    for part in ("AB", "C"):
        path = out / ("generations-" + part + ".jsonl")
        if part == "C":
            verify_file(out / "AB.sha256")
            check(len(rows(out / "generations-AB.jsonl")) == 120, "AB count")
            refs = {g["id"]: g["page"] for g in rows(DATA / "gold.jsonl")}
        with path.open("x") as f:
            for phase in part:
                v = "degraded" if phase == "B" else "original"
                with Measure() as perf:
                    for i, q in enumerate(qs):
                        k = q["id"]
                        for m in (
                            METHODS if (i + (phase == "B")) % 2 == 0 else METHODS[::-1]
                        ):
                            p = (
                                refs[k]
                                if phase == "C"
                                else branches[m]["variants"][v]["rankings"][k]["top"]
                            )
                            r = dict(id=k, phase=phase, method=m, page=p)
                            if p is None:
                                r.update(error="No indexed page", answer="")
                            else:
                                ext = "png" if m == "vis" else "txt"
                                src = out / v / (p + "." + ext)
                                r["sha256"] = digest(src)
                                check(r["sha256"] == pages[v][p][ext], k)
                                try:
                                    r.update(infer(proc, model, src, q["question"], m))
                                except Exception:
                                    r.update(error=traceback.format_exc(), answer="")
                                    torch.cuda.empty_cache()
                            print(json.dumps(r, ensure_ascii=False), file=f, flush=True)
                            print(phase, k, m, "error" if "error" in r else "done")
                log["phases"][phase] = perf.stats
            os.fsync(f.fileno())
        check(len(rows(path)) == 60 * len(part), part)
        log[part] = digest(path)
        log["end_" + part] = time.time()
        save_json(out / ("reader-" + part + ".json"), log)
        freeze(out, part + ".sha256", [path, out / ("reader-" + part + ".json")])
    print("Sealed 180 records")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
