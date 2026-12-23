"""Review final answers without mode labels and verify released grades."""

import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from .run import inputs, jobs

out = Path("results/phase3")


def read(file):
    return [json.loads(s) for s in file.read_text().splitlines()]


def complete(row):
    return (
        row["status"] == 200 and row["finish"] == "stop" and bool(row["answer"].strip())
    )


def events(answer, key):
    expected = Counter(map(tuple, key))
    actual = Counter()
    invalid = schema = 0
    fields = ["hora", "equipamento", "evento"]
    empty = False
    try:
        items = json.loads(answer)
    except ValueError:
        items = None
        invalid = 1
    if isinstance(items, list):
        empty = not items
        for item in items:
            if (
                isinstance(item, dict)
                and set(item) == set(fields)
                and all(isinstance(v, str) for v in item.values())
            ):
                actual[tuple(item[f] for f in fields)] += 1
            else:
                schema = 1
                actual[("bad object",)] += 1
    elif not invalid:
        schema = 1

    def differences(counter):
        return [list(t) for t in counter.elements()]

    return dict(
        matched=sum((expected & actual).values()),
        missed=differences(expected - actual),
        extra=differences(actual - expected),
        empty_positive=int(empty and bool(expected)),
        false_positive=int(not expected and bool(actual)),
        invalid=invalid,
        schema=schema,
    )


def manual(k):
    return k.startswith(("G", "long", "compact", "short", "title", "search"))


def blind(rows):
    items = sorted({(a["case"], a["answer"]) for a in rows if manual(a["case"])})
    random.Random(924).shuffle(items)
    return items


def grade(a, key, verdict):
    k = a["case"]
    ans = a["answer"].strip()
    if k.startswith("L"):
        stats = events(ans, key)
        a.update(stats)
        label = (
            "extraction error"
            if any(stats[f] for f in ("invalid", "schema", "missed", "extra"))
            else "pass"
        )
    elif manual(k):
        label = verdict
        if label == "pass" and (
            (k.startswith("title") and len(ans.split()) > 6)
            or (k.startswith("search") and len(ans.split()) > 15)
        ):
            label = "word limit"
    elif k.startswith("judge"):
        try:
            val = json.loads(ans)
        except ValueError:
            val = None
        label = (
            "pass"
            if isinstance(val, dict) and set(val) == {"valida"} and val["valida"] is key
            else "wrong verdict or format"
        )
    else:
        label = "pass" if ans == key else "wrong value or format"
    a["grade"] = label if complete(a) else "incomplete"
    return a


def summary(rows):
    groups = defaultdict(list)
    for a in rows:
        groups[a["mode"]].append(a)
    for m, g in groups.items():
        ok = [a for a in g if complete(a)]
        print(
            m, "n/complete/pass", len(g), len(ok), sum(a["grade"] == "pass" for a in g)
        )
        print(
            "medians",
            {
                f: round(median(a[f] for a in ok), 3) if ok else None
                for f in ("seconds", "input", "generated", "prompt_ms", "generation_ms")
            },
        )
        if "matched" in g[0]:
            print(
                {
                    f: sum(a[f] for a in g)
                    for f in (
                        "matched",
                        "empty_positive",
                        "false_positive",
                        "invalid",
                        "schema",
                    )
                },
                "miss/extra",
                *[sum(len(a[f]) for a in g) for f in ("missed", "extra")],
            )
        print("errors", [(a["case"], a["grade"]) for a in g if a["grade"] != "pass"])


def process(stage, action, labels=None):
    file = out / (stage + ".jsonl")
    rows = read(file if action == "verify" else Path("runs/p3" + stage + ".jsonl"))
    expected = list(jobs(stage))
    assert len(rows) == len(expected)
    for a, (k, _, m, _, seed, via) in zip(rows, expected):
        assert (a["case"], a["mode"], a["seed"], a["via"]) == (k, m, seed, via)
    keys = {k: key for k, _, key in inputs(stage)}
    items = blind(rows)
    if action == "blind":
        for i, (k, s) in enumerate(items):
            print(i, k, s)
        print("distinct answers", len(items))
        return
    if action == "score" and items:
        assert labels and labels["count"] == len(items)
    for a in rows:
        verdict = None
        if manual(a["case"]):
            if action == "verify":
                verdict = a["grade"]
            else:
                verdict = labels["errors"].get(
                    str(items.index((a["case"], a["answer"]))), "pass"
                )
        updated = grade(dict(a), keys[a["case"]], verdict)
        if action == "verify":
            assert updated == a
        a.update(updated)
    summary(rows)
    if action == "score":
        with file.open("x") as f:
            for a in rows:
                print(json.dumps(a, ensure_ascii=False), file=f)


if __name__ == "__main__":
    action, stage = sys.argv[1:3]
    assert action in ("blind", "score", "verify")
    process(stage, action, json.loads(sys.argv[3]) if len(sys.argv) > 3 else None)
