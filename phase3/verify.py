"""Offline paired checks. No GPU, network request or Switchyard install required."""

from statistics import median

from .followup import batches as checks
from .followup import fixtures
from .pipeline import batches
from .score import complete, events, out, process, read


def pipeline(stage="E"):
    rows = read(out / (stage + ".jsonl"))
    assert len(rows) == (12 if stage == "E" else 6)
    for policy in ("full", "rules") if stage == "E" else ("fields",):
        arm = [r for r in rows if r["policy"] == policy]
        assert sorted(r["case"] for r in arm) == sorted(sum(batches, []))
        steps = [s for r in arm for s in r["steps"]]
        for r in arm:
            if r["case"].startswith("L"):
                score = events(r["answer"], fixtures[r["case"]][1])
                assert (r["grade"] == "pass") == (
                    r["outcome"] == "extract"
                    and not any(
                        score[f] for f in ["invalid", "schema", "extra", "missed"]
                    )
                )
            for s in r["steps"]:
                assert s["via"] == "switchyard"
                if policy == "full":
                    assert s["mode"] == "on"
        ok = [
            r
            for r in arm
            if all(complete(s) for s in r["steps"]) and r["answer"].strip()
        ]
        print(
            policy,
            len(steps),
            "calls",
            len(ok),
            "complete",
            sum(r["grade"] == "pass" for r in arm),
            "correct",
            "median seconds",
            round(median(r["seconds"] for r in ok), 3),
            "median tokens",
            median(sum(s["generated"] for s in r["steps"]) for r in ok),
        )
        print([(r["case"], r["grade"]) for r in arm if r["grade"] != "pass"])


def followup():
    rows = read(out / "followup.jsonl")
    assert [(a["case"], a["repeat"], a["arm"], a["seed"]) for a in rows] == sum(
        list(checks()), []
    )
    for a in rows:
        assert all(
            a[k] == v for k, v in events(a["answer"], fixtures[a["case"]][1]).items()
        )
    controls = [
        a
        for a in read(out / "A.jsonl")
        if a["mode"] == "off"
        and a["case"] in {r["case"] for r in rows if r["arm"] == "schema"}
    ]
    for arm in ("base", "example", "schema", "unconstrained"):
        g = controls if arm == "unconstrained" else [a for a in rows if a["arm"] == arm]
        print(
            arm,
            len(g),
            "trials",
            sum(
                complete(a)
                and not any(a[f] for f in ("invalid", "schema", "extra", "missed"))
                for a in g
            ),
            "exact",
            sum(a["empty_positive"] for a in g),
            "empty positive",
            sum(a["invalid"] for a in g),
            "invalid",
        )


def lengths():
    rows = read(out / "B.jsonl") + read(out / "C.jsonl")
    for tag in ("G", "short", "long", "compact"):
        for mode in ("on", "medium", "off"):
            group = [
                a
                for a in rows
                if a["case"] in [tag + str(i) for i in range(1, 4)]
                and a["mode"] == mode
            ]
            assert len(group) == 3 and sorted(a["seed"] for a in group) == [
                32000,
                32001,
                32002,
            ]
            ok = [a for a in group if complete(a)]
            print(
                tag,
                mode,
                "correct",
                sum(a["grade"] == "pass" for a in group),
                "medians (input, generated, seconds, prompt ms, generation ms)",
                *[
                    round(median(a[f] for a in ok), 2)
                    for f in (
                        "input",
                        "generated",
                        "seconds",
                        "prompt_ms",
                        "generation_ms",
                    )
                ],
            )


if __name__ == "__main__":
    for stage in "ABCD":
        if (out / (stage + ".jsonl")).exists():
            process(stage, "verify")
    if (out / "C.jsonl").exists():
        lengths()
    if (out / "fields.jsonl").exists():
        pipeline("fields")
    if (out / "E.jsonl").exists():
        pipeline()
    if (out / "followup.jsonl").exists():
        followup()
    if (out / "lengths.json").exists():
        import json

        from .lengths import summarize

        values = json.loads((out / "lengths.json").read_text())
        counts = {
            (a["case"], a["mode"]): a["generated"]
            for stage in ("B", "C")
            for a in read(out / (stage + ".jsonl"))
        }
        assert len(values) == len({(a["case"], a["mode"]) for a in values}) == 36
        assert all(counts[a["case"], a["mode"]] == a["generated"] for a in values)
        summarize(values)
    if (out / "repeat.jsonl").exists():
        originals = [
            a
            for a in read(out / "A.jsonl")
            if a["case"].startswith("L06") and a["mode"] == "on"
        ]
        repeated = read(out / "repeat.jsonl")
        assert len(repeated) == 6
        for a, b in zip(originals * 2, repeated):
            assert all(a[k] == b[k] for k in ("case", "seed", "mode", "input"))
            assert all(
                b[k] == v
                for k, v in events(b["answer"], fixtures[b["case"]][1]).items()
            )
        for key in ("L06a", "L06b", "L06c"):
            print(
                key,
                "same-seed empty outcomes",
                [a["empty_positive"] for a in originals + repeated if a["case"] == key],
            )
