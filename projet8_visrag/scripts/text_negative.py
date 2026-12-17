"""Negative controls on copies only. Reuse recorded queries and the production retrieval/reader functions."""

import argparse
import shutil
import tempfile
from pathlib import Path

import numpy as np
from assets import digest
from reader_fixture import save_json
from text_answer import run as answer
from text_search import QUESTIONS, check, load, read, search


def run(source, dest):
    src = source / "original"
    record = read(source / "search.json")
    manifest = read(source / "build.json")["variants"]["original"]["index_manifest"]
    check(
        record["query_hash"] == digest(source / "queries.npy")
        and record["question_hash"] == digest(QUESTIONS),
        "Query mismatch",
    )
    qs = dict(
        zip(
            record["ids"],
            np.load(source / "queries.npy", allow_pickle=False),
            strict=True,
        )
    )
    idx, matrix = load(src, manifest)
    rejected = {}
    with tempfile.TemporaryDirectory() as scratch:
        for name, message in [
            ("index.npy", "Index hash"),
            ("p1.txt", "Changed page"),
            ("index.json", "Index manifest hash"),
        ]:
            folder = Path(scratch) / name
            shutil.copytree(src, folder)
            with (folder / name).open("ab") as f:
                f.write(b"!")
            try:
                load(folder, manifest)
            except ValueError as exc:
                check(str(exc) == message, exc)
                rejected[name] = str(exc)
            else:
                raise AssertionError(name)
    dest.mkdir(parents=True, exist_ok=False)
    results = {}
    for variant, keep in [("sans_p6", set(idx["pages"]) - {"p6"}), ("vide", {"p8"})]:
        folder = dest / variant
        folder.mkdir()
        rows = [i for i, w in enumerate(idx["windows"]) if w["page"] in keep]
        pages = {p: v for p, v in idx["pages"].items() if p in keep}
        for p in pages:
            shutil.copyfile(src / (p + ".txt"), folder / (p + ".txt"))
        np.save(folder / "index.npy", matrix[rows], allow_pickle=False)
        save_json(
            folder / "index.json",
            dict(
                idx,
                pages=pages,
                windows=[idx["windows"][i] for i in rows],
                index_sha256=digest(folder / "index.npy"),
            ),
        )
        results[variant] = search(folder, digest(folder / "index.json"), qs)
    save_json(
        dest / "search.json",
        {
            "variants": results,
            "question_hash": digest(QUESTIONS),
            "source_run": source.name,
        },
    )
    answer(dest)
    a = read(dest / "answers.json")["variants"]
    check(
        len(a["vide"]) == len(qs)
        and all(
            r == {"page": None, "error": "empty_index"} for r in a["vide"].values()
        ),
        "Blank case",
    )
    r = a["sans_p6"]["q09"]
    check(r["page"] != "p6" and "75 MRU" not in r["prompt"], "Evidence present")
    save_json(
        dest / "controls.json",
        {
            "rejected": rejected,
            "blank_skipped": len(a["vide"]),
            "withheld": "p6",
            "q09": {"page": r["page"], "answer": r["answer"]},
        },
    )
    load(src, manifest)
    print(rejected, r["page"], r["answer"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    run(args.source, args.dest)
