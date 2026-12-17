"""Shared measurement and integrity helpers. No annotation access."""

import json
import sys
import threading
import time
from pathlib import Path

import psutil
from assets import ROOT, digest

DATA = ROOT / "data/final"
QUESTIONS = DATA / "questions.jsonl"
QUALITIES = ("original", "degraded")
METHODS = ("text", "vis")


def read(p):
    return json.loads(p.read_text())


def rows(p):
    return list(map(json.loads, p.read_text().splitlines()))


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


class Measure:
    def __init__(self, gpu=True):
        self.gpu = gpu
        self.peak = 0

    def sample(self):
        try:
            procs = [self.proc] + self.proc.children(recursive=True)
            rss = 0
            for p in procs:
                try:
                    rss += p.memory_info().rss
                except psutil.NoSuchProcess:
                    pass
            self.peak = max(self.peak, rss)
        except psutil.NoSuchProcess:
            pass

    def watch(self):
        while not self.stop.wait(0.05):
            self.sample()

    def __enter__(self):
        if self.gpu:
            self.cuda = sys.modules["torch"].cuda
            self.cuda.synchronize()
            self.cuda.reset_peak_memory_stats()
        self.proc = psutil.Process()
        self.stop = threading.Event()
        self.worker = threading.Thread(target=self.watch, daemon=True)
        self.sample()
        self.worker.start()
        self.t = time.perf_counter()
        return self

    def __exit__(self, *args):
        if self.gpu:
            self.cuda.synchronize()
        self.stats = {"wall_s": time.perf_counter() - self.t}
        self.stop.set()
        self.worker.join()
        self.sample()
        self.stats["rss_mib"] = self.peak / 2**20
        if self.gpu:
            self.stats.update(
                allocated_mib=self.cuda.max_memory_allocated() / 2**20,
                reserved_mib=self.cuda.max_memory_reserved() / 2**20,
            )


def freeze(out, name, files):
    with (out / name).open("x") as f:
        for p in files:
            f.write(f"{digest(p)}  {p.relative_to(ROOT, walk_up=True)}\n")


def verify_file(manifest):
    for line in manifest.read_text().splitlines():
        sha, name = line.split(maxsplit=1)
        check(digest(ROOT / name) == sha, name)


def stage(out, name, files):
    verify_file(DATA / "v2.sha256")
    verify_file(out / "prepare.sha256")
    files = [Path(p).resolve() for p in files]
    manifest = out / (name + ".sha256")
    if manifest.exists():
        verify_file(manifest)
    else:
        freeze(out, name, files)
