"""Post-run check of the 18 local responses from each arm. No model calls."""

import json
from pathlib import Path

from paired import fields, route
from router import choose


def replay(stage):
    outputs = {}
    count = 0
    for line in Path(f"results/phase2/{stage}.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["via"] != "local":
            continue
        k = row["case"]
        m = choose(*fields(k))
        assert m == row["mode"] and m in ("missing", "clarify")
        revised = route(k, row["repeat"], "local", explain=True)
        assert revised["via"] == "local"
        ans = revised["answer"]
        if m == "clarify":
            assert ans == row["answer"]
        else:
            assert ans.startswith(row["answer"])
        if k == "E3":
            assert all(
                term in ans for term in ["R-10", "R-11", "RT-08", "outro equipamento"]
            )
        if k == "B4":
            assert "inspeção" in ans and "R-11" in ans
        assert outputs.setdefault(k, ans) == ans
        count += 1
    assert count == 18 and len(outputs) == 6
    return outputs


direct = replay("D")
assert direct == replay("E")
print(json.dumps(direct, ensure_ascii=False, indent=2))
