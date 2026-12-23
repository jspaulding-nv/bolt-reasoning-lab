"""Exploratory checks selected after inspecting early extraction errors."""

import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from phase2.lab import call, modes, post, warm

from .logs import cases
from .score import events

fixtures = {k: (text, key) for k, text, key in cases()}
example = (
    "Exemplo independente: 06:45 parada de V-81. Correção: era V-18.\n"
    'Resposta: [{"hora":"06:45","equipamento":"V-18","evento":"parada"}]\n'
    "Agora extraia somente o registro abaixo.\n"
)
schema = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "hora": {"type": "string"},
            "equipamento": {"type": "string"},
            "evento": {"type": "string", "enum": ["alarme", "parada"]},
        },
        "required": ["hora", "equipamento", "evento"],
        "additionalProperties": False,
    },
}


def trial(job):
    k, r, arm, seed = job
    text, key = fixtures[k]
    if arm == "example":
        task, note = text.split("\n", 1)
        text = task + "\n" + example + note
    if arm != "schema":
        a = call((k, r, "on", text, seed, "direct"))
    else:
        start = time.perf_counter()
        a = dict(case=k, repeat=r, mode="off", seed=seed, via="direct")
        try:
            res = post(
                "v1/chat/completions",
                dict(
                    model="bolt",
                    messages=[dict(role="user", content=text)],
                    temperature=1.0,
                    top_p=0.95,
                    max_tokens=16384,
                    seed=seed,
                    stream=False,
                    cache_prompt=False,
                    chat_template_kwargs=modes["off"],
                    json_schema=schema,
                ),
            )
            c = res["choices"][0]
            u = res["usage"]
            t = res["timings"]
            a.update(
                status=200,
                answer=c["message"].get("content") or "",
                finish=c["finish_reason"],
                input=u["prompt_tokens"],
                generated=u["completion_tokens"],
                prompt_ms=t["prompt_ms"],
                generation_ms=t["predicted_ms"],
                cached=t.get("cache_n"),
            )
        except Exception as e:
            a.update(status=getattr(e, "code", 0), answer="", finish=type(e).__name__)
        a["seconds"] = time.perf_counter() - start
    a.update(arm=arm, **events(a["answer"], key))
    return a


def batches():
    for i, order in enumerate([["base", "example"], ["example", "base"]]):
        for arm in order:
            yield [("L06a", j + 1, arm, 36000 + j) for j in range(i * 3, i * 3 + 3)]
    for i in (1, 3, 6):
        yield [
            (f"L{i:02d}{suffix}", 1, "schema", 31000 + (i - 1) * 3 + j)
            for j, suffix in enumerate("abc")
        ]


if __name__ == "__main__":
    warm()
    with Path("runs/p3followup.jsonl").open("x") as f, ThreadPoolExecutor(3) as pool:
        for batch in batches():
            for a in pool.map(trial, batch):
                print(json.dumps(a, ensure_ascii=False), file=f, flush=True)
                print(a["case"], a["arm"], a["status"], a["finish"], flush=True)
