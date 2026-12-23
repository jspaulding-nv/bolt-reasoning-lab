"""Retokenize final text only with the same local server. No reasoning trace needed."""

import json
from pathlib import Path
from statistics import median

from phase2.lab import post

from .score import read


def measure():
    records = []
    for stage in ("B", "C"):
        for a in read(Path("runs/p3" + stage + ".jsonl")):
            if stage == "B" and a["case"] not in ("G1", "G2", "G3"):
                continue
            tokens = post(
                "tokenize",
                dict(content=a["answer"], add_special=False, parse_special=False),
            )["tokens"]
            records.append(
                dict(
                    case=a["case"],
                    mode=a["mode"],
                    answer_tokens=len(tokens),
                    generated=a["generated"],
                )
            )
    assert len(records) == 36
    with Path("runs/p3lengths.json").open("x") as f:
        json.dump(records, f, indent=2)
    return records


def summarize(records):
    for tag in ("G", "short", "long", "compact"):
        for mode in ("on", "medium", "off"):
            g = [
                a
                for a in records
                if a["mode"] == mode
                and a["case"] in [tag + str(i) for i in range(1, 4)]
            ]
            assert len(g) == 3
            print(
                tag,
                mode,
                "visible",
                median(a["answer_tokens"] for a in g),
                "generated",
                median(a["generated"] for a in g),
            )


if __name__ == "__main__":
    summarize(measure())
