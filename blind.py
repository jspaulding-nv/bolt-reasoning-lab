import json
import random
from pathlib import Path

from pilot import save

rows = list(map(json.loads, Path("scored.jsonl").read_text().splitlines()))
assert len(rows) == 108
ids = [i for i, a in enumerate(rows) if a["case"][0] == "E"]
random.Random(379813).shuffle(ids)
save("mapping.json", ids)
with open("blind.txt", "w") as f:
    for n, i in enumerate(ids):
        a = rows[i]
        print(n, a["case"], a["answer"].strip(), file=f)
if not Path("grades.json").exists():
    save("grades.json", {str(n): "" for n in range(len(ids))})
