"""One seed per case, identical inputs at both concurrency levels."""

import sys

from expanded import P
from lab import modes, prompt, run, warm

cases = ["E2", "E4", "B2", "B3", "B4", "B5"]


def record(i):
    equipment = ["ventilador", "compressor", "filtro", "motor"][i % 4]
    return f"Registro {i}: o documento AX-{i} descreve a inspeção do {equipment} auxiliar X-{i} na área de manutenção preventiva.\n"


def long_prompt(k):
    task, question, evidence = prompt(k).split("\n", 2)
    return "\n".join(
        [
            task,
            question,
            "".join(record(i) for i in range(1, 143)),
            evidence,
            "".join(record(i) for i in range(143, 285)),
        ]
    )


def jobs():
    for j in range(0, len(cases), 3):
        for m in modes:
            for k in cases[j : j + 3]:
                yield k, 1, m, long_prompt(k), 17100 + list(P).index(k), "direct"


if __name__ == "__main__":
    n = int(sys.argv[1])
    assert n in (1, 3)
    warm()
    run("C" + str(n), jobs(), n)
