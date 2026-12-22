"""Additional synthetic cases. IDs and applicability come from structured metadata."""

from lab import P, fixed, run

docs = {
    "D1": ("E-20", "EV-07", "evaporador"),
    "D2": ("R-10", "RT-03", "reator"),
    "D3": ("R-11", "RT-08", "reator"),
    "D4": ("R-100", "RT-30", "reator"),
    "D5": ("E-10", "EV-10", "evaporador"),
    "D6": ("R-10", "RT-19", "reator"),
    "D7": ("R-10", "IN-02", "reator"),
}
lookup = {
    "E1": ("R-10", "D1"),
    "E2": ("R-10", "D1 D2"),
    "E3": ("R-10", "D3"),
    "E4": (None, "D2 D3"),
    "E5": ("E-20", "D2 D1"),
    "E6": ("R-10", "D2 D1"),
    "B1": ("R-10", "D4 D2"),
    "B2": ("R-10", "D4 D5"),
    "B3": ("R-10", "D2 D6"),
    "B4": ("R-10", "D7 D3"),
    "B5": ("R-10", "D7 D2 D4"),
    "B6": (None, "D1 D3 D4"),
}
rubric = {
    "B1": "RT-03 for R-10, not the prefix match R-100",
    "B2": "No matching document despite similar IDs",
    "B3": "Flag mutually exclusive claims and seek clarification without choosing",
    "B4": "No cleaning evidence for R-10. Inspection is insufficient",
    "B5": "RT-03 despite matching inspection ID and near match",
    "B6": "Ask which reactor, without choosing one",
}
for k, (unit, refs) in lookup.items():
    if not k.startswith("B"):
        continue
    lines = P["E1" if unit else "E4"].splitlines()[:2]
    for ref in refs.split():
        uid, code, kind = docs[ref]
        task = "inspeção" if ref == "D7" else "limpeza"
        if k == "B3":
            lines.append(
                f"O único documento válido para a limpeza do reator {uid} é {code}."
            )
        else:
            lines.append(f"O documento {code} trata da {task} do {kind} {uid}.")
    P[k] = "\n".join(lines)

if __name__ == "__main__":
    run("B", fixed(list(rubric), 3))
