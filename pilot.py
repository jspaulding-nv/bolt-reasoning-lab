import json
import sys
import time
import urllib.request
from pathlib import Path


def post(path, data):
    req = urllib.request.Request(
        "http://127.0.0.1:18713/" + path,
        json.dumps(data, ensure_ascii=False).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=1200) as f:
        return json.load(f)


SOURCE = Path(__file__).resolve().parent / "cases"
cases = json.loads((SOURCE / "prompts.json").read_text())
keys = json.loads((SOURCE / "keys.json").read_text())
assert len(keys) == 12
modes = {
    "on": dict(enable_thinking=True),
    "medium": dict(enable_thinking=True, medium_effort=True),
    "off": dict(enable_thinking=False),
}


def payload(k, m):
    return dict(
        messages=[dict(role="user", content=cases[k])], chat_template_kwargs=modes[m]
    )


def save(name, obj):
    Path(name).write_text(json.dumps(obj, ensure_ascii=False, indent=2))


def run(stage, k, m, r):
    out = Path(stage + ".jsonl")
    if out.exists() and any(
        (a["case"], a["mode"], a["repeat"]) == (k, m, r)
        for a in map(json.loads, out.read_text().splitlines())
    ):
        return
    data = dict(
        **payload(k, m),
        model="bolt",
        temperature=1.0,
        top_p=0.95,
        max_tokens=16384,
        seed=17000 + r * 100 + list(cases).index(k),
        cache_prompt=False,
        stream=False,
    )
    a = dict(
        case=k,
        mode=m,
        repeat=r,
        seed=data["seed"],
        status=None,
        answer="",
        finish=None,
        flags=[],
    )
    t = time.monotonic()
    try:
        res = post("v1/chat/completions", data)
        a.update(status=200, seconds=time.monotonic() - t)
        c = res["choices"][0]
        u = res["usage"]
        tm = res["timings"]
        a.update(
            answer=c["message"].get("content") or "",
            finish=c["finish_reason"],
            input=u["prompt_tokens"],
            generated=u["completion_tokens"],
            prompt_ms=tm["prompt_ms"],
            generation_ms=tm["predicted_ms"],
            cached=tm.get(
                "cache_n", u.get("prompt_tokens_details", {}).get("cached_tokens")
            ),
        )
        if a["finish"] != "stop":
            a["flags"].append(a["finish"])
        if not a["answer"].strip():
            a["flags"].append("missing")
        if k.startswith("L"):
            try:
                json.loads(a["answer"])
            except ValueError:
                a["flags"].append("invalid JSON")
    except Exception as e:
        a.update(status=getattr(e, "code", a["status"]), seconds=time.monotonic() - t)
        a["flags"].append(repr(e))
    with out.open("a") as f:
        print(json.dumps(a, ensure_ascii=False), file=f)
    print(
        stage,
        k,
        m,
        r,
        round(a["seconds"], 2),
        a.get("generated"),
        a["flags"],
        flush=True,
    )


if __name__ == "__main__":
    if sys.argv[1:] not in (["preflight"], ["smoke"], ["scored"]):
        sys.exit("Usage: python3 pilot.py {preflight,smoke,scored}")
    stage = sys.argv[1]
    if stage == "preflight":
        if any(
            Path(name).exists()
            for name in ("scored.jsonl", "smoke.jsonl", "warmup.jsonl")
        ):
            sys.exit("Use a fresh working directory for a new preflight.")
        save("prompts.json", cases)
        save("keys.json", keys)
        renders = {m: post("apply-template", payload("E1", m))["prompt"] for m in modes}
        save("renders.json", renders)
        for m, p in renders.items():
            print(m, repr(p[-500:]))
        if not (
            renders["on"].rstrip().endswith("<think>")
            and "reasoning effort: efficient" not in renders["on"]
            and "reasoning effort: efficient" in renders["medium"]
            and renders["medium"].rstrip().endswith("<think>")
            and renders["off"].rstrip().endswith("<think></think>")
        ):
            sys.exit("Unexpected template. Inspect renders.json before proceeding.")
        save("verified.json", renders)
        sys.exit(0)
    if (
        not Path("verified.json").is_file()
        or cases != json.loads(Path("prompts.json").read_text())
        or keys != json.loads(Path("keys.json").read_text())
    ):
        sys.exit("Run preflight in a fresh directory with these cases first.")
    if stage == "smoke":
        for k in ["EW", "LW", "E1", "E2", "L2", "L4"]:
            for m in modes:
                run("warmup" if k.endswith("W") else stage, k, m, 0)
    elif stage == "scored":
        smoke = list(map(json.loads, Path("smoke.jsonl").read_text().splitlines()))
        if (
            len(smoke) != 12
            or {(a["case"], a["mode"]) for a in smoke}
            != {(k, m) for k in ("E1", "E2", "L2", "L4") for m in modes}
            or any(a["flags"] or a["cached"] != 0 or not a["generated"] for a in smoke)
        ):
            sys.exit("Smoke check failed. Inspect smoke.jsonl and server settings.")
        for r in range(3):
            for k in keys:
                for m in list(modes)[r:] + list(modes)[:r]:
                    run(stage, k, m, r + 1)
