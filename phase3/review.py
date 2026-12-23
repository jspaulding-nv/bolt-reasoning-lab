"""Review the final outputs from the pipeline separately from intermediate decisions."""

import json
import random
import sys
from pathlib import Path

from .followup import fixtures
from .score import events, out, read


def review(name, labels=None):
    rows = read(Path("runs/p3" + name + ".jsonl"))
    assert len(rows) == (12 if name == "E" else 6)
    answers = sorted(
        {(a["case"], a["answer"]) for a in rows if a["outcome"] == "answer"}
    )
    random.Random(3145).shuffle(answers)
    if labels is None:
        for i, (k, s) in enumerate(answers):
            print(i, k, s)
        print("distinct answers", len(answers))
        return
    assert labels["count"] == len(answers)
    for a in rows:
        k = a["case"]
        step = a["outcome"]
        if k.startswith("L") and step == "extract":
            stats = events(a["answer"], fixtures[k][1])
            passed = not any(stats[f] for f in ("invalid", "schema", "missed", "extra"))
            grade = "pass" if passed else "extraction error"
        elif k == "G5" and step == "clarify":
            grade = "pass"
        elif step == "answer" and k.startswith("G"):
            grade = labels["errors"].get(str(answers.index((k, a["answer"]))), "pass")
        else:
            grade = "unexpected outcome: " + step
        a["grade"] = grade
    with (out / (name + ".jsonl")).open("x") as f:
        for a in rows:
            print(json.dumps(a, ensure_ascii=False), file=f)


if __name__ == "__main__":
    review(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else None)
