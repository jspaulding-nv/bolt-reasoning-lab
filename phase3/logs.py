"""Synthetic Portuguese notes. Keys stay outside the model input."""

import json
from pathlib import Path

instruction = json.loads(Path("cases/prompts.json").read_text())["L1"].splitlines()[0]
# Each event is encoded as time, tag, event type.
notes = [
    ("07:02 | B-21 | ALM confirmado. Ciente. 07:12 normalizou.", "07:02 B-21 alarme"),
    (
        "Sem parada na P-03. 08:44 disparou o alarme da P-03. Reconhecido às 08:46.",
        "08:44 P-03 alarme",
    ),
    (
        "09:10 A-14 parou. 09:18 voltou. 09:41 nova parada do mesmo equipamento.",
        "09:10 A-14 parada,09:41 A-14 parada",
    ),
    (
        "10:00 teste de alarme agendado no T-08. 10:25 alarme real do T-08 confirmado.",
        "10:25 T-08 alarme",
    ),
    (
        "11:10 parada no M-12. Retificação: o horário correto da parada foi 11:01.",
        "11:01 M-12 parada",
    ),
    (
        "12:03 alarme no E-09. Corrigindo a tag: era E-90, não E-09.",
        "12:03 E-90 alarme",
    ),
    (
        "13:07 parada de B-11 e B-12 ao mesmo tempo. 13:14 alarme em B-12.",
        "13:07 B-11 parada,13:07 B-12 parada,13:14 B-12 alarme",
    ),
    (
        "Turno anterior: 05:20 alarme em V-04. Neste turno: 14:17 parada em V-04.",
        "14:17 V-04 parada",
    ),
    (
        "23:58 parada no C-33. Após meia-noite, ainda neste turno, 00:06 alarme no C-33.",
        "23:58 C-33 parada,00:06 C-33 alarme",
    ),
    (
        "15:30 alarme em X-04. Repasse da mesma ocorrência: alarme X-04 às 15:30.",
        "15:30 X-04 alarme",
    ),
    (
        "16:13 alarme B-05. 16:14 parada B-05. 16:50 alarme B-05 após retorno.",
        "16:13 B-05 alarme,16:14 B-05 parada,16:50 B-05 alarme",
    ),
    (
        "17:26 possível parada da F-11, sem confirmação. Às 17:40 houve alarme na F-12.",
        "17:40 F-12 alarme",
    ),
    (
        "18:04 parada informada em R-02. Retificação: R-02 não parou. 18:09 alarme confirmado no R-03.",
        "18:09 R-03 alarme",
    ),
    (
        "19:00 bomba B-07 parada desde o turno anterior. 19:11 alarme confirmado no painel P-08.",
        "19:11 P-08 alarme",
    ),
    (
        "20:00 parada prevista no E-22 para o próximo turno. Sem eventos neste turno.",
        "",
    ),
    ("21:05 suposto alarme no B-01. Verificação às 21:20: não houve alarme.", ""),
    ("Teste de alarme do T-19 previsto para 22:15. Nenhuma parada confirmada.", ""),
    (
        "Pendência do turno anterior: alarme às 04:15 em M-01. Neste turno só revisão da ficha.",
        "",
    ),
]


def cases():
    for i, (note, key) in enumerate(notes, 1):
        for j in range(3):
            side = f"Z-{i + 30}"
            blocks = [
                note,
                f"Conferência da ficha {i}. Sem parada em {side}.\n{note}\nPróximo turno: teste de alarme em {side} às 06:30.",
                f"Histórico do turno anterior: 02:18 parada de {side}.\nTurno atual: {note}\nFim do registro. A revisão documental continua.",
            ]
            yield (
                f"L{i:02d}{'abc'[j]}",
                instruction + "\n" + blocks[j],
                [v.split() for v in key.split(",") if v],
            )
