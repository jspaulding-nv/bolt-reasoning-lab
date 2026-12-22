import json
import re
from collections import Counter
from pathlib import Path
from statistics import median

from pilot import keys, modes, save

rows = list(map(json.loads, Path("scored.jsonl").read_text().splitlines()))
assert len({(a["case"], a["mode"], a["repeat"]) for a in rows}) == len(rows) == 108
mapping = json.loads(Path("mapping.json").read_text())
grades = json.loads(Path("grades.json").read_text())
expected_rows = {(k, m, r) for k in keys for m in modes for r in range(1, 4)}
if {(a["case"], a["mode"], a["repeat"]) for a in rows} != expected_rows:
    raise ValueError("Unexpected case, repetition or mode")
if sorted(mapping) != [i for i, a in enumerate(rows) if a["case"].startswith("E")]:
    raise ValueError("Invalid equipment answer mapping")
if set(grades) != set(map(str, range(len(mapping)))) or not all(
    v.strip() for v in grades.values()
):
    raise ValueError("Finish grading all equipment responses in grades.json")
errors = []
for i, a in enumerate(rows):
    k = a["case"]
    a["complete"] = (
        a["status"] == 200 and a["finish"] == "stop" and bool(a["answer"].strip())
    )
    if k.startswith("E"):
        grade = grades[str(mapping.index(i))]
        a.update(
            correct=int(grade == "pass" and a["complete"]),
            wrong=int(grade == "wrong equipment"),
        )
        if not a["correct"]:
            errors.append((i, grade, a["answer"]))
    else:
        expected = Counter(
            re.findall(r"(\d\d:\d\d) / ([A-Z]-\d\d) / (alarme|parada)", keys[k])
        )
        actual = Counter()
        invalid = schema = 0
        try:
            objs = json.loads(a["answer"])
        except ValueError:
            invalid = 1
            objs = []
        fields = ["hora", "equipamento", "evento"]
        if not isinstance(objs, list):
            schema = 1
            objs = [objs]
        for o in objs:
            if (
                isinstance(o, dict)
                and set(o) == set(fields)
                and all(isinstance(v, str) for v in o.values())
            ):
                actual[tuple(o[f] for f in fields)] += 1
            else:
                schema = 1
                actual[("invalid object",)] += 1
        missed, extra = expected - actual, actual - expected
        a.update(
            missed=missed.total(),
            extra=extra.total(),
            invalid=invalid,
            schema=schema,
            empty_fp=int(not expected and bool(actual)),
        )
        if missed or extra or invalid or schema or not a["complete"]:
            errors.append(
                (
                    i,
                    dict(
                        missed=list(missed.elements()),
                        extra=list(extra.elements()),
                        invalid=invalid,
                        schema=schema,
                    ),
                    a["answer"],
                )
            )
save(
    "errors.json",
    [
        dict(
            case=rows[i]["case"],
            mode=rows[i]["mode"],
            repeat=rows[i]["repeat"],
            error=e,
            answer=s,
            flags=rows[i]["flags"],
        )
        for i, e, s in errors
    ],
)
save("evaluated.json", rows)
stats = {}
for t in "EL":
    for m in modes:
        group = [a for a in rows if a["case"][0] == t and a["mode"] == m]
        ok = [a for a in group if a["complete"]]
        metrics = (
            "correct wrong" if t == "E" else "missed extra invalid schema empty_fp"
        )
        d = {key: sum(a[key] for a in group) for key in metrics.split()}
        d.update(
            completed=len(ok),
            tokens=median(a["generated"] for a in ok) if ok else None,
            seconds=median(a["seconds"] for a in ok) if ok else None,
        )
        stats[t + m] = d
        print(t, m, d)
save("stats.json", stats)
