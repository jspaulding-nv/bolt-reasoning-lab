"""Review unique equipment responses blind, then join the grade to each record."""

import json
import random
import re
import sys
from collections import Counter
from pathlib import Path
from statistics import median

from context import cases
from expanded import lookup, rubric
from lab import modes

keys = json.loads(Path("cases/keys.json").read_text())


def extraction(a):
    expected = Counter(
        re.findall(r"(\d\d:\d\d) / ([A-Z]-\d\d) / (alarme|parada)", keys[a["case"]])
    )
    try:
        objs = json.loads(a["answer"])
        fields = ["hora", "equipamento", "evento"]
        if not isinstance(objs, list) or not all(
            isinstance(o, dict)
            and set(o) == set(fields)
            and all(isinstance(v, str) for v in o.values())
            for o in objs
        ):
            raise ValueError
        actual = Counter(tuple(o[f] for f in fields) for o in objs)
    except ValueError:
        return "invalid JSON or schema"
    return (
        "pass"
        if actual == expected
        else f"missing {list((expected - actual).elements())}, extra {list((actual - expected).elements())}"
    )


def read(folder, stage):
    rows = list(map(json.loads, (folder / (stage + ".jsonl")).read_text().splitlines()))
    ids = {"A": list(lookup)[:6], "B": list(rubric), "C": cases}.get(
        stage[0], list(lookup) + [k for k in keys if k.startswith("L")]
    )
    fixed = stage[0] in "ABC"
    expected = {
        (k, r, m)
        for k in ids
        for r in range(1, 2 if stage.startswith("C") else 4)
        for m in (modes if fixed else ["policy"])
    }
    assert len(rows) == len(expected) and expected == {
        (a["case"], a["repeat"], a["mode"] if fixed else "policy") for a in rows
    }
    return rows


def unique(rows):
    items = sorted(
        {(a["case"], a["answer"]) for a in rows if not a["case"].startswith("L")}
    )
    random.Random(3041).shuffle(items)
    return items


def summarize(rows):
    groups = {
        m: [a for a in rows if a["mode"] == m]
        for m in sorted({a["mode"] for a in rows})
    }
    groups["all"] = rows
    groups["calls"] = [a for a in rows if a["via"] != "local"]
    for m, g in groups.items():
        ok = [a for a in g if a["finish"] in ("local", "stop") and a["answer"].strip()]

        def med(field):
            values = [a[field] for a in ok if a.get(field) is not None]
            return round(median(values), 6) if values else None

        print(
            m,
            len(g),
            len(ok),
            sum(a["grade"] == "pass" for a in g),
            *[med(f) for f in ["seconds", "generated", "prompt_ms", "generation_ms"]],
        )
    for a in rows:
        if a["grade"] != "pass":
            print(a["case"], a["mode"], a["repeat"], a["grade"])


if __name__ == "__main__":
    action, stage = sys.argv[1:3]
    rows = read(Path("results/phase2" if action == "verify" else "runs"), stage)
    items = unique(rows)
    if action == "blind":
        for i, (k, s) in enumerate(items):
            print(i, k, s)
        sys.exit()
    if action == "score":
        labels = json.loads(sys.argv[3])
        assert len(items) == int(sys.argv[4]) and all(
            int(i) < len(items) for i in labels
        )
        for a in rows:
            if a["case"].startswith("L"):
                grade = extraction(a)
            else:
                grade = labels.get(str(items.index((a["case"], a["answer"]))), "pass")
            if a["finish"] not in ("local", "stop") or not a["answer"].strip():
                grade = "incomplete"
            a["grade"] = grade
        with open("results/phase2/" + stage + ".jsonl", "x") as out:
            for a in rows:
                print(json.dumps(a, ensure_ascii=False), file=out)
    else:
        assert action == "verify"
        for a in rows:
            if a["case"].startswith("L") and a["finish"] == "stop":
                assert a["grade"] == extraction(a)
    summarize(rows)
