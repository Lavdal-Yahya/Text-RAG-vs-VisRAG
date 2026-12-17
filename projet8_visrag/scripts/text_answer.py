"""Generate using only the full OCR of the top retrieved page. No labels."""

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
from text_search import QUESTIONS, check, read, top
from transformers import AutoProcessor, Qwen2VLForConditionalGeneration


@torch.inference_mode()
def run(out):
    search = read(out / "search.json")
    check(digest(QUESTIONS) == search["question_hash"], "Question file changed")
    dest = out / "answers.json"
    check(not dest.exists(), "Answers already present")
    verify()
    questions = read(QUESTIONS)
    transformers.set_seed(42)
    torch.cuda.reset_peak_memory_stats()
    t = time.perf_counter()
    proc = AutoProcessor.from_pretrained(str(MODEL), local_files_only=True)
    model, info = Qwen2VLForConditionalGeneration.from_pretrained(
        str(MODEL),
        local_files_only=True,
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
        output_loading_info=True,
    )
    check(not any(info.values()), "Unclean generator load")
    model.eval().to("cuda")
    torch.cuda.synchronize()
    log = {
        "load_s": time.perf_counter() - t,
        "system": SYSTEM,
        "revision": LOCK["revision"],
        "code": digest(Path(__file__)),
        "helper": digest(ROOT / "scripts/reader_check.py"),
        "variants": {},
    }
    generation = {
        "max_new_tokens": 48,
        "do_sample": False,
        "num_beams": 1,
        "temperature": 1.0,
        "top_p": 1.0,
        "top_k": 50,
    }
    log["generation"] = generation
    for variant, r in search["variants"].items():
        folder = out / variant
        check(digest(folder / "ranking.json") == r["sha256"], "Changed rankings")
        results = read(folder / "ranking.json")
        pages = read(folder / "index.json")["pages"]
        rows = {}
        for name, question in questions.items():
            t = time.perf_counter()
            page = top(results[name]["ranking"])
            if page is None:
                rows[name] = {"page": None, "error": "empty_index"}
                continue
            path = folder / (page + ".txt")
            sha = digest(path)
            check(sha == pages[page]["sha256"], "Mutated context")
            prompt, data = make_input(proc, path, question, "ocr")
            length = data.input_ids.shape[1]
            check(
                "pixel_values" not in data
                and path.read_text() in prompt
                and length + 48 <= model.config.text_config.max_position_embeddings,
                "Context issue",
            )
            torch.cuda.synchronize()
            t1 = time.perf_counter()
            ids = model.generate(**data, **generation)[0, length:].tolist()
            answer = proc.tokenizer.decode(
                ids, skip_special_tokens=True, clean_up_tokenization_spaces=False
            )
            torch.cuda.synchronize()
            rows[name] = {
                "page": page,
                "sha256": sha,
                "question": question,
                "prompt": prompt,
                "input_tokens": length,
                "output_ids": ids,
                "answer": answer,
                "ended": ids[-1] in model.generation_config.eos_token_id,
                "prepare_s": t1 - t,
                "generate_s": time.perf_counter() - t1,
            }
            print(variant, name, page, repr(answer))
        log["variants"][variant] = rows
    log.update(
        peak_allocated_mib=torch.cuda.max_memory_allocated() / 2**20,
        peak_reserved_mib=torch.cuda.max_memory_reserved() / 2**20,
        peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
    )
    save_json(dest, log)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
