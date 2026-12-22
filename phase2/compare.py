"""Cross-check paired runs and rebuild the comparative tables without a GPU."""

import json
from collections import Counter
from pathlib import Path
from statistics import median

from expanded import lookup
from grade import extraction, read
from lab import P, modes

folder = Path("results/phase2")
pilot = list(
    map(json.loads, Path("results/pilot/scored.jsonl").read_text().splitlines())
)
data = {
    s: read(folder, s)
    for s in ("A", "B", "C1", "C3", "D", "E")
    if (folder / (s + ".jsonl")).exists()
}


def key(a):
    return a["case"], a["repeat"], a["mode"]


def completed(a):
    if a["via"] == "local":
        return a["finish"] == "local" and bool(a["answer"].strip())
    return a["status"] == 200 and a["finish"] == "stop" and bool(a["answer"].strip())


def summarize(label, g):
    ok = [a for a in g if completed(a)]
    print(
        label,
        "total",
        len(g),
        "completed",
        len(ok),
        "correct",
        sum(a["grade"] == "pass" for a in g),
        "median sec",
        round(median(a["seconds"] for a in ok), 5) if ok else None,
    )


def paired(left, right):
    x = {key(a): a for a in left}
    y = {key(a): a for a in right}
    assert len(x) == len(left) == len(right) == len(y) and x.keys() == y.keys()
    assert all(x[k]["seed"] == y[k]["seed"] for k in x)
    return [(x[k], y[k]) for k in x]


for stage, g in data.items():
    for a in g:
        assert a["seed"] == 17000 + 100 * a["repeat"] + list(P).index(a["case"])
        if not completed(a):
            assert a["grade"] != "pass"
        elif a["case"].startswith("L"):
            assert extraction(a) == a["grade"]
    if stage.startswith("C"):
        print(
            stage, "input range", min(a["input"] for a in g), max(a["input"] for a in g)
        )
    print(stage, "cache", Counter(a.get("cached") for a in g if a["via"] != "local"))
    if stage in ("D", "E"):
        summarize(stage + " equipment", [a for a in g if a["case"] in lookup])
        summarize(
            stage + " equipment calls",
            [a for a in g if a["case"] in lookup and a["via"] != "local"],
        )
        summarize(stage + " logs", [a for a in g if a["case"].startswith("L")])
    else:
        for m in modes:
            summarize(stage + " " + m, [a for a in g if a["mode"] == m])

paired([a for a in pilot if a["case"].startswith("E")], data["A"])
if "B" in data:
    for m in modes:
        group = [a for a in data["A"] + data["B"] if a["mode"] == m]
        summarize("A+B " + m, group)
        if "C1" in data:
            selected = {a["case"] for a in data["C1"]}
            summarize(
                "C short " + m,
                [a for a in group if a["case"] in selected and a["repeat"] == 1],
            )
if "C3" in data:
    pairs = paired(data["C1"], data["C3"])
    assert all(a["input"] == b["input"] for a, b in pairs)
    print(
        "C changed grades",
        [
            (key(a), a["grade"], b["grade"])
            for a, b in pairs
            if a["grade"] != b["grade"]
        ],
    )
if "E" in data:
    pairs = paired(data["D"], data["E"])
    calls = [
        (a, b)
        for a, b in pairs
        if a["via"] != "local" and completed(a) and completed(b)
    ]
    print("matched calls", len(calls))
    for f in ("answer", "generated", "input", "grade"):
        print(f, "identical", sum(a[f] == b[f] for a, b in calls))
    print(
        "median paired E minus D ms",
        round(1000 * median(b["seconds"] - a["seconds"] for a, b in calls), 3),
    )
    print("changed answers", [key(a) for a, b in calls if a["answer"] != b["answer"]])
    for m in modes:
        print(
            m,
            "median paired E minus D ms",
            round(
                1000
                * median(
                    b["seconds"] - a["seconds"] for a, b in calls if a["mode"] == m
                ),
                3,
            ),
        )

if "E" in data:
    routes = {
        "medium": ["E2", "E5", "E6", "B1", "B5"],
        "on": ["B3"],
        "clarify": ["E4", "B6"],
        "missing": ["E1", "E3", "B2", "B4"],
        "off": [f"L{i}" for i in range(1, 7)],
    }
    fixed = {key(a): a for a in pilot if a["case"].startswith("L")}
    fixed.update({key(a): a for a in data["A"] + data["B"]})
    for stage, via in [("D", "direct"), ("E", "switchyard")]:
        g = data[stage]
        for a in g:
            assert a["case"] in routes[a["mode"]]
            if a["mode"] in modes:
                assert a["via"] == via
                ref = fixed[key(a)]
                assert ref["seed"] == a["seed"] and ref["input"] == a["input"]
            else:
                assert a["via"] == "local" and a["generated"] == 0
        print(stage, "route counts", Counter(a["mode"] for a in g))
        summarize(stage + " calls", [a for a in g if a["via"] != "local"])
