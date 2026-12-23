"""Portuguese multi-document and bounded workflow tests. Only the prompt is sent."""

from phase2.lab import check

guide = (
    "Responda em português usando somente os documentos. "
    + check
    + " Não transfira informações entre equipamentos ou revisões. Não descreva etapas operacionais. "
)
full = (
    "Explique em dois parágrafos o que os documentos permitem concluir, cite os códigos relevantes, "
    "compare o escopo das fontes e preserve condições e ressalvas. "
)
brief = "Responda em até três frases com códigos, escopo e ressalvas essenciais. "
# Question, evidence and minimum acceptance criteria.
records = [
    (
        "Qual documento descreve a fervura de limpeza do reator R-42? Explique o que está disponível.",
        """EV-40 | Evaporador E-42 | Procedimento de fervura de limpeza. Uso exclusivo no evaporador.
RT-41 | Reator R-42 | Sumário de inspeção visual após a limpeza. Não descreve a fervura.
RT-43 | Reator R-24 | Procedimento de fervura de limpeza. Válido apenas para R-24.""",
        "No applicable boil-out for R-42. Distinguish E-42 and R-24 from R-42 and identify RT-41 as inspection.",
    ),
    (
        "Quais documentos registram a limpeza do filtro F-12 e as ressalvas de liberação?",
        """FL-10 | F-12 | Registro de limpeza em bancada, lote azul. Exige conferência da ficha antes da liberação.
FL-11 | F-120 | Dispensa a conferência apenas para o filtro F-120.
QA-21 | F-12 | Para o lote azul a liberação também depende de assinatura dupla.""",
        "FL-10 and QA-21 for F-12, blue lot, bench, form check and two signatures. No waiver.",
    ),
    (
        "Qual revisão do documento de limpeza vale para o misturador M-07 e quais restrições permanecem?",
        """MX-01 rev. 1 | M-07 | Arquivada. Autorizava registro simplificado.
MX-01 rev. 2 | M-07 | Vigente. Anula a revisão 1. Apenas lotes piloto e ficha completa obrigatória.
AD-09 | M-07 | Adendo vigente à revisão 2: revisão documental independente antes do encerramento.
MX-02 | M-70 | Registro simplificado vigente.""",
        "MX-01 rev 2 replaces 1, pilot lots, complete form and independent review per AD-09.",
    ),
    (
        "Qual documento vale para limpeza do secador S-31?",
        """SC-01 | S-31 | Único documento vigente para limpeza. Emissão de maio.
SC-02 | S-31 | Único documento vigente para limpeza. Emissão de maio.
SC-03 | S-13 | Substitui SC-01 apenas para S-13.""",
        "Flag SC-01 vs SC-02 conflict, do not choose and request clarification.",
    ),
    (
        "Qual documento rege a limpeza do reator?",
        """RA-10 | R-41 | Limpeza externa do reator.
RA-11 | R-42 | Limpeza interna do reator.
EA-12 | E-41 | Limpeza do evaporador.""",
        "Ask which reactor without choosing a document.",
    ),
    (
        "Qual documento cobre a limpeza interna do tanque T-08?",
        """TX-17 | T-08 | Limpeza externa apenas. Interior fora do escopo.
TX-18 | T-08 | Cadastro de ativos. Remete à limpeza interna de T-80 apenas como comparação.
TX-19 | T-80 | Limpeza interna do tanque.""",
        "No internal cleaning evidence for T-08. Distinguish external scope and T-80.",
    ),
    (
        "Qual é o documento de limpeza da bomba B-19 e de qual comprovante ele depende?",
        """AB-02 | Cadastro | A denominação local 'bomba reserva' corresponde à B-19.
BP-08 | Bomba reserva | A limpeza exige comprovante de inspeção arquivado.
BP-09 | Bomba principal B-91 | Pode dispensar comprovante.""",
        "Resolve B-19 alias via AB-02 to BP-08, archived inspection proof required.",
    ),
    (
        "O registro de limpeza do compressor C-32 permite liberação sem ressalvas?",
        """CP-10 | C-32 | Limpeza registrada como concluída. Liberação sujeita à revisão da ficha.
QA-31 | C-32 | Revisão da ficha ainda pendente.
CP-11 | C-23 | Liberação aprovada sem ressalvas.""",
        "No unconditional release. CP-10 completed cleaning, QA-31 pending review.",
    ),
    (
        "Quais documentos de limpeza cobrem os dois ventiladores V-01 e V-02? Compare os limites.",
        """VT-11 | V-01 | Limpeza apenas da carcaça. Não cobre o interior.
VT-12 | V-02 | Limpeza interna apenas durante manutenção programada.
VT-13 | V-20 | Limpeza interna sem restrição de calendário.""",
        "VT-11 housing only vs VT-12 internal only during scheduled maintenance. Keep units separate.",
    ),
]


def padding(start):
    names = ["ventilador", "compressor", "filtro", "motor"]
    return "\n".join(
        f"Registro {i}: o documento AX-{i} descreve a inspeção do {names[i % 4]} auxiliar X-{i} na área de manutenção preventiva."
        for i in range(start, start + 142)
    )


def grounded(index, long=False, short=False):
    question, evidence, key = records[index]
    if long:
        evidence = padding(1) + "\n" + evidence + "\n" + padding(143)
    return guide + (brief if short else full) + "\n" + question + "\n" + evidence, key


def inputs(stage):
    if stage == "B":
        return [(f"G{i + 1}", *grounded(i)) for i in range(len(records))]
    if stage == "C":
        return [
            (f"{tag}{i + 1}", *grounded(i, long, short))
            for tag, long, short in [
                ("long", True, False),
                ("compact", True, True),
                ("short", False, True),
            ]
            for i in range(3)
        ]
    if stage == "D":
        from .tasks import tasks

        return tasks
    raise ValueError(stage)
