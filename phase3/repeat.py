"""Repeat the original correction batch twice with its initial seeds and concurrency."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from phase2.lab import warm

from .followup import trial

if __name__ == "__main__":
    warm()
    with Path("runs/p3repeat.jsonl").open("x") as file, ThreadPoolExecutor(3) as pool:
        for rep in (2, 3):
            jobs = [
                ("L06" + suffix, rep, "base", 31015 + j)
                for j, suffix in enumerate("abc")
            ]
            for r in pool.map(trial, jobs):
                print(json.dumps(r, ensure_ascii=False), file=file, flush=True)
                print(
                    rep,
                    r["case"],
                    r["status"],
                    r["finish"],
                    r["generated"],
                    r["answer"][:130],
                )
