"""Run from the repository root. Each stage writes a new file."""

import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
from pathlib import Path

P = json.loads(Path("cases/prompts.json").read_text())
modes = {
    "on": dict(enable_thinking=True),
    "medium": dict(enable_thinking=True, medium_effort=True),
    "off": dict(enable_thinking=False),
}
check = "Confira o tipo e o identificador do equipamento antes de selecionar um documento. Se a pergunta não identificar um único equipamento, pergunte explicitamente qual é e não escolha um documento. Se os trechos forem conflitantes, informe o conflito e peça esclarecimento."


def prompt(k):
    if k.startswith("L"):
        return P[k]
    instruction, text = P[k].split("\n", 1)
    return instruction + " " + check + "\n" + text


def post(path, data, port=18713):
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/" + path,
        json.dumps(data, ensure_ascii=False).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=1200) as f:
        return json.load(f)


def call(job):
    k, r, m, s, seed, via = job
    start = time.perf_counter()
    a = dict(case=k, repeat=r, mode=m, seed=seed, via=via)
    try:
        data = dict(
            messages=[dict(role="user", content=s)],
            model="bolt",
            temperature=1.0,
            top_p=0.95,
            max_tokens=16384,
            seed=seed,
            cache_prompt=False,
            stream=False,
        )
        if via == "switchyard":
            data["model"] = "bolt-" + m
        else:
            data["chat_template_kwargs"] = modes[m]
        res = post("v1/chat/completions", data, 18714 if via == "switchyard" else 18713)
        c = res["choices"][0]
        u = res["usage"]
        tm = res.get("timings", {})
        a.update(
            status=200,
            answer=c["message"].get("content") or "",
            finish=c["finish_reason"],
            input=u["prompt_tokens"],
            generated=u["completion_tokens"],
            prompt_ms=tm.get("prompt_ms"),
            generation_ms=tm.get("predicted_ms"),
            cached=tm.get(
                "cache_n", u.get("prompt_tokens_details", {}).get("cached_tokens")
            ),
        )
    except Exception as exc:
        a.update(status=getattr(exc, "code", 0), answer="", finish=type(exc).__name__)
        if isinstance(exc, urllib.error.HTTPError):
            print(exc.read()[:300])
    a["seconds"] = time.perf_counter() - start
    return a


def run(name, jobs, n=1):
    with open("runs/" + name + ".jsonl", "x") as f, ThreadPoolExecutor(n) as pool:
        it = iter(jobs)
        while batch := list(islice(it, n)):
            for a in pool.map(call, batch):
                print(json.dumps(a, ensure_ascii=False), file=f, flush=True)
                print(
                    name,
                    a["case"],
                    a["finish"],
                    a.get("input"),
                    round(a["seconds"], 2),
                    flush=True,
                )


def fixed(ids, reps):
    for r in range(1, reps + 1):
        for k in ids:
            for m in (list(modes) * 2)[r - 1 : r + 2]:
                yield k, r, m, prompt(k), 17000 + r * 100 + list(P).index(k), "direct"


def warm():
    for m in modes:
        a = call(("EW", 0, m, P["EW"], 17000, "direct"))
        assert a["finish"] == "stop" and a["answer"] and a["cached"] == 0, a


if __name__ == "__main__":
    warm()
    run("A", fixed([k for k in P if k.startswith("E") and k != "EW"], 3))
