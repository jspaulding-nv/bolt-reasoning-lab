"""Alternate direct and proxied requests for the same case and seed."""

import json
import time

from expanded import P, docs, lookup
from lab import call, modes, prompt
from router import choose, explained_reply, local_reply


def fields(k):
    if k.startswith("L"):
        return ("shift_log_extraction", None, None)
    unit, refs = lookup[k]
    return (
        "cleaning_lookup",
        unit,
        [
            dict(
                unit=docs[ref][0],
                code=docs[ref][1],
                task="inspection" if ref == "D7" else "cleaning",
            )
            for ref in refs.split()
        ],
    )


def route(k, r, via, explain=False):
    args = fields(k)
    start = time.perf_counter()
    m = choose(*args)
    seed = 17000 + r * 100 + list(P).index(k)
    if m in modes:
        a = call((k, r, m, prompt(k), seed, via))
    else:
        a = dict(
            case=k,
            repeat=r,
            mode=m,
            seed=seed,
            via="local",
            answer=explained_reply(m, args[1], args[2])
            if explain
            else local_reply(m, args[1]),
            status=None,
            finish="local",
            generated=0,
            input=0,
        )
    a["seconds"] = time.perf_counter() - start
    return a


def main():
    import argparse

    from switchyard_rust.server import Server

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--explain",
        action="store_true",
        help="Use the post-run metadata explanation in local replies",
    )
    options = parser.parse_args()
    ids = list(lookup) + [f"L{i}" for i in range(1, 7)]
    with (
        Server("phase2/routes.toml", 18714),
        open("runs/D.jsonl", "x") as d,
        open("runs/E.jsonl", "x") as e,
    ):
        for m in modes:
            for via in ("direct", "switchyard"):
                a = call(("EW", 0, m, P["EW"], 17000, via))
                assert a["answer"] and a["finish"] == "stop", a
        for r in range(1, 4):
            for i, k in enumerate(ids):
                arms = [("direct", d), ("switchyard", e)]
                if (i + r) % 2:
                    arms.reverse()
                for via, f in arms:
                    a = route(k, r, via, options.explain)
                    print(json.dumps(a, ensure_ascii=False), file=f, flush=True)
                    print(k, r, via, a["finish"], round(a["seconds"], 3), flush=True)


if __name__ == "__main__":
    main()
