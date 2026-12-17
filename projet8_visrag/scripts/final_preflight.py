"""Token budget before generation. No labels."""

import sys
from pathlib import Path

from final_common import QUALITIES, QUESTIONS, check, rows
from reader_assets import MODEL
from reader_check import SYSTEM
from reader_fixture import save_json
from text_search import MODEL as E5
from transformers import AutoConfig, AutoProcessor, AutoTokenizer


def run(out):
    t = AutoTokenizer.from_pretrained(str(E5), local_files_only=True)
    proc = AutoProcessor.from_pretrained(str(MODEL), local_files_only=True)
    budget = AutoConfig.from_pretrained(
        str(MODEL), local_files_only=True
    ).text_config.max_position_embeddings

    def ids(s):
        return t(s, add_special_tokens=False, truncation=False, verbose=False).input_ids

    qs = [q["question"] for q in rows(QUESTIONS)]
    longest = max(qs, key=lambda q: len(proc.tokenizer.encode(q)))
    meta = {"budget": budget, "pages": {}}
    for v in QUALITIES:
        texts = sorted((out / v).glob("p*.txt"))
        check(len(texts) == 45, "OCR coverage")
        for path in texts:
            s = path.read_text()
            check(
                not s.strip() or ids("passage: " + s) == ids("passage:") + ids(s), path
            )
            messages = [
                {"role": "system", "content": SYSTEM},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Page :\n" + s},
                        {"type": "text", "text": "\nQuestion : " + longest},
                    ],
                },
            ]
            prompt = proc.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
            n = len(proc.tokenizer.encode(prompt))
            check(n + 48 <= budget, path)
            meta["pages"][v + "/" + path.stem] = n
    print(
        "Longest OCR prompt with longest question",
        max(meta["pages"].values()),
        "context",
        budget,
    )
    save_json(out / "preflight.json", meta)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
