"""Rebuild the published scores without a model or network access."""

import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent
reference = root / "results/pilot"
with TemporaryDirectory() as tmp:
    work = Path(tmp)
    for file, count in [
        ("warmup.jsonl", 6),
        ("smoke.jsonl", 12),
        ("scored.jsonl", 108),
    ]:
        rows = [
            json.loads(line) for line in (reference / file).read_text().splitlines()
        ]
        if len(rows) != count or any(
            r["flags"]
            or r["cached"] != 0
            or r["status"] != 200
            or r["finish"] != "stop"
            for r in rows
        ):
            sys.exit(f"Unexpected data in {file}")
    for case in {r["case"] for r in rows}:
        for repeat in range(1, 4):
            seeds = {
                r["seed"] for r in rows if r["case"] == case and r["repeat"] == repeat
            }
            if len(seeds) != 1:
                sys.exit("Unpaired seeds")
    for name in ("scored.jsonl", "grades.json"):
        shutil.copy(reference / name, work)
    for script in ("blind.py", "report.py"):
        subprocess.run([sys.executable, root / script], cwd=work, check=True)
    for name in ("mapping.json", "stats.json", "errors.json"):
        if json.loads((work / name).read_text()) != json.loads(
            (reference / name).read_text()
        ):
            sys.exit(f"Mismatch in {name}")
print("Verified the blind mapping, all six summaries and individual errors.")
