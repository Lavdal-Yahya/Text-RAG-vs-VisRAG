"""Paired inference, freezing both retrieval conditions before the reference-page control."""

import json
import random
import resource
import sys
import time
from pathlib import Path

import torch
import transformers
from assets import ROOT, digest
from reader_assets import LOCK, MODEL, verify
from reader_check import SYSTEM, make_input
from reader_fixture import save_json
from transformers import AutoProcessor, Qwen2VLForConditionalGeneration


def read(path):
    return json.loads(path.read_text())


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


@torch.inference_mode()
def run(out):
    verify()
    transformers.set_seed(42)
    questions = ROOT / "data/pilot/questions.jsonl"
    qs = records(questions)
    order = random.Random(42)
    order.shuffle(qs)
    links = read(out / "ocr.json")["pages"]
    branches = {
        method: read(out / method / "search.json") for method in ("text", "vis")
    }
    assert all(x["qs_sha256"] == digest(questions) for x in branches.values())
    torch.cuda.reset_peak_memory_stats()
    t = time.perf_counter()
    proc = AutoProcessor.from_pretrained(str(MODEL), local_files_only=True)
    proc.image_processor.size = {
        "shortest_edge": 256 * 28**2,
        "longest_edge": 1280 * 28**2,
    }
    model, info = Qwen2VLForConditionalGeneration.from_pretrained(
        str(MODEL),
        local_files_only=True,
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
        output_loading_info=True,
    )
    if any(info.values()):
        raise RuntimeError(info)
    model.eval().to("cuda")
    torch.cuda.synchronize()
    cfg = {
        "max_new_tokens": 48,
        "do_sample": False,
        "num_beams": 1,
        "temperature": 1.0,
        "top_p": 1.0,
        "top_k": 50,
    }
    log = {
        "load_s": time.perf_counter() - t,
        "system": SYSTEM,
        "config": cfg,
        "revision": LOCK["revision"],
        "seed": 42,
        "code": digest(Path(__file__)),
        "image_size": proc.image_processor.size,
    }

    def infer(path, q, method):
        t = time.perf_counter()
        prompt, data = make_input(proc, path, q, "image" if method == "vis" else "ocr")
        length = data.input_ids.shape[1]
        vis = int((data.input_ids == model.config.image_token_id).sum())
        assert (vis > 0) == (
            method == "vis"
        ) and length + 48 <= model.config.text_config.max_position_embeddings
        if method == "text":
            assert path.read_text() in prompt
        torch.cuda.synchronize()
        gen = time.perf_counter()
        ids = model.generate(**data, **cfg)[0, length:].tolist()
        answer = proc.tokenizer.decode(
            ids, skip_special_tokens=True, clean_up_tokenization_spaces=False
        )
        torch.cuda.synchronize()
        return {
            "prepare_s": gen - t,
            "generate_s": time.perf_counter() - gen,
            "input_tokens": length,
            "visual_tokens": vis,
            "prompt": prompt,
            "output_ids": ids,
            "answer": answer,
            "ended": ids[-1] in model.generation_config.eos_token_id,
        }

    for m, ext in [("text", "txt"), ("vis", "png")]:
        infer(
            ROOT
            / ("runs/ocr-02/" + ("ocr" if m == "text" else "pages") + "/p1." + ext),
            "Quel est le titre ?",
            m,
        )
    for part in ["AB", "C"]:
        path = out / f"generations-{part}.jsonl"
        if part == "C":
            assert log["AB"] == digest(out / "generations-AB.jsonl")
            refs = {r["id"]: r["page"] for r in records(ROOT / "data/pilot/gold.jsonl")}
        with path.open("x") as f:
            for phase in part:
                v = "degraded" if phase == "B" else "original"
                for i, q in enumerate(qs):
                    k = q["id"]
                    for method in (
                        ["text", "vis"]
                        if (i + (phase == "B")) % 2 == 0
                        else ["vis", "text"]
                    ):
                        p = (
                            refs[k]
                            if part == "C"
                            else branches[method]["variants"][v]["rankings"][k][
                                "order"
                            ][0]
                        )
                        ext = "png" if method == "vis" else "txt"
                        src = out / v / (p + "." + ext)
                        sha = digest(src)
                        assert sha == links[v][p][ext]
                        row = dict(
                            id=k,
                            phase=phase,
                            method=method,
                            page=p,
                            sha256=sha,
                            **infer(src, q["question"], method),
                        )
                        f.write(json.dumps(row, ensure_ascii=False) + "\n")
                        f.flush()
                        print(phase, k, method, p, repr(row["answer"]))
        log[part] = digest(path)
        save_json(
            out / f"freeze-{part}.json",
            {"sha256": log[part], "count": len(records(path))},
        )
    log.update(
        peak_mib=torch.cuda.max_memory_allocated() / 2**20,
        reserved_mib=torch.cuda.max_memory_reserved() / 2**20,
        rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
    )
    save_json(out / "reader.json", log)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
