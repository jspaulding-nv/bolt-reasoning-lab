"""From the repository root use python3 -m phase3.run A (or B, C, D)."""

import sys

from phase2.lab import modes, run, warm

from . import logs


def inputs(stage):
    if stage == "A":
        return list(logs.cases())
    from .questions import inputs as questions

    return questions(stage)


def jobs(stage):
    items = inputs(stage)
    assert len(items) % 3 == 0
    for i in range(0, len(items), 3):
        j = i // 3 % 3
        for mode in (list(modes) * 2)[j : j + 3]:
            for index, (key, text, _) in enumerate(items[i : i + 3], i):
                seed = 31000 + 1000 * "ABCD".index(stage) + index
                if stage == "C":
                    seed = 32000 + index % 3
                yield key, 1, mode, text, seed, "direct"


if __name__ == "__main__":
    stage = sys.argv[1]
    warm()
    run("p3" + stage, jobs(stage), 3)
