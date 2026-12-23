"""Short, bounded workflows. Exact labels and prose rubrics are kept separate."""

classify = "Classifique o pedido. Retorne somente uma palavra: consulta para uma pergunta documental, extracao para eventos de turno, ou titulo para criar um título. Pedido: "
clarity = "O pedido de consulta especifica qual equipamento por identificador? Retorne somente claro ou esclarecer. Pedido: "
rewrite = "Reescreva a pergunta como uma única consulta de busca em português com no máximo 15 palavras. Preserve a tarefa, os códigos e as negações. Não responda. Pergunta: "
evaluate = "Verifique se a resposta é sustentada exclusivamente pelo trecho. Retorne apenas um objeto JSON com a chave valida e valor booleano. "
title = "Crie um título descritivo em português de até seis palavras, incluindo a tag. Só o título. Texto: "
formatting = "Reformate em uma linha por equipamento. Use exatamente TAG | CÓDIGO na ordem fornecida, sem cabeçalho nem explicações. "
tasks = [
    ("class1", classify + "Onde está a ficha de limpeza de V-42?", "consulta"),
    ("class2", classify + "Liste em JSON as paradas deste turno.", "extracao"),
    ("clear1", clarity + "Preciso da ficha de inspeção da bomba.", "esclarecer"),
    ("clear2", clarity + "Qual documento vale para o rotor M-83?", "claro"),
    (
        "search1",
        rewrite + "Você poderia localizar a ficha de limpeza do R-42, não a do E-42?",
        "Search for cleaning record R-42 and explicitly exclude E-42. No answer. Up to 15 words.",
    ),
    (
        "search2",
        rewrite + "E para a bomba B-03, onde vejo a revisão 2 do documento BP-16?",
        "Keep B-03, BP-16 and revision 2. No answer. Up to 15 words.",
    ),
    (
        "format1",
        formatting + "Para E-14 vale EV-71. Para R-14 vale RT-71.",
        "E-14 | EV-71\nR-14 | RT-71",
    ),
    (
        "format2",
        formatting + "T-05 consta em TX-70. T-50 consta em TX-07.",
        "T-05 | TX-70\nT-50 | TX-07",
    ),
    (
        "judge1",
        evaluate
        + "Trecho: A ficha da bomba B-07 é BP-81. Resposta: A ficha da bomba B-70 é BP-81.",
        False,
    ),
    (
        "judge2",
        evaluate
        + "Trecho: A revisão 3 substitui a revisão 2 em T-12. Resposta: Para T-12 a revisão 2 foi substituída pela 3.",
        True,
    ),
    (
        "title1",
        title + "Inspeção de T-82 aguarda revisão da ficha.",
        "T-82, pending inspection review, no invented status, up to six words.",
    ),
    (
        "title2",
        title + "O alarme de C-16 foi cancelado após confirmação de teste.",
        "C-16 and cancelled alarm, up to six words.",
    ),
]
