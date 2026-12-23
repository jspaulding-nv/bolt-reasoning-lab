"""Run two policies through the same gateway. Each worker executes a whole request."""

import argparse
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from phase2.lab import P, call, modes
from phase3.logs import cases, instruction
from phase3.questions import grounded, records
from phase3.tasks import clarity, classify, rewrite

logs = {k: text.split("\n", 1)[1] for k, text, _ in cases()}
batches = [["G1", "G2", "L11c"], ["G4", "G5", "L16a"]]
# Synthetic index. Search returns the same scoped bundle for an exact tag match.
index = {
    "R-42": (0, False),
    "F-12": (1, False),
    "S-31": (3, True),
}  # bundle ID, conflict flag


# Known workflow and optional equipment ID in a hypothetical structured UI.
metadata = {
    "G1": ("consulta", "R-42"),
    "G2": ("consulta", "F-12"),
    "G4": ("consulta", "S-31"),
    "G5": ("consulta", None),
    "L11c": ("extracao", None),
    "L16a": ("extracao", None),
}


def search(query):
    tags = re.findall(r"(?<![A-Z0-9-])[A-Z]-[0-9]+(?![A-Z0-9-])", query.upper())
    hits = {index[t] for t in tags if t in index}
    return next(iter(hits)) if len(hits) == 1 else None


def workflow(job):
    key, policy = job
    start = time.perf_counter()
    steps = []

    def ask(step, text, mode):
        offset = {"extract": 1, "answer": 3}[step] if policy == "fields" else len(steps)
        seed = 35000 + 100 * (batches[0] + batches[1]).index(key) + offset
        a = call(
            (step, 1, "on" if policy == "full" else mode, text, seed, "switchyard")
        )
        steps.append(a)
        if a["finish"] != "stop" or not a["answer"].strip():
            raise RuntimeError("incomplete")
        return a["answer"].strip()

    def respond():
        log = key.startswith("L")
        question = (
            ("Extraia os eventos do turno em JSON.\n" + logs[key])
            if log
            else records[int(key[1:]) - 1][0]
        )
        if policy == "fields":
            category, unit = metadata[key]
        else:
            category = ask("class", classify + question, "off")
        if category == "extracao":
            return "extract", ask("extract", instruction + "\n" + question, "medium")
        if category != "consulta":
            return "invalid class", ""
        clear = (
            ("claro" if unit else "esclarecer")
            if policy == "fields"
            else ask("clarity", clarity + question, "medium")
        )
        if clear == "esclarecer":
            return "clarify", "Qual é o identificador do equipamento?"
        if clear != "claro":
            return "invalid clarity", ""
        query = unit if policy == "fields" else ask("search", rewrite + question, "off")
        result = search(query)
        if result is None:
            return "no match", "Nenhum conjunto de documentos localizado."
        # Use original question with the retrieved bundle, even on an incorrect hit.
        hit, conflict = result
        prompt = grounded(hit)[0].replace(records[hit][0], question)
        return "answer", ask("answer", prompt, "on" if conflict else "medium")

    try:
        outcome, text = respond()
    except RuntimeError:
        outcome, text = "incomplete", ""
    return dict(
        case=key,
        policy=policy,
        outcome=outcome,
        answer=text,
        steps=steps,
        seconds=time.perf_counter() - start,
    )


def main():
    from switchyard_rust.server import Server

    parser = argparse.ArgumentParser()
    parser.add_argument("--fields", action="store_true")
    fields = parser.parse_args().fields

    with (
        Server("phase2/routes.toml", 18714),
        ThreadPoolExecutor(3) as pool,
        Path("runs/p3fields.jsonl" if fields else "runs/p3E.jsonl").open("x") as f,
    ):
        for mode in modes:
            a = call(("EW", 0, mode, P["EW"], 17000, "switchyard"))
            assert a["finish"] == "stop" and a["answer"]
        for i, batch in enumerate(batches):
            order = ["full", "rules"] if i == 0 else ["rules", "full"]
            for policy in ["fields"] if fields else order:
                for row in pool.map(workflow, [(k, policy) for k in batch]):
                    print(json.dumps(row, ensure_ascii=False), file=f, flush=True)
                    print(
                        row["case"],
                        policy,
                        row["outcome"],
                        round(row["seconds"], 2),
                        flush=True,
                    )


if __name__ == "__main__":
    main()
