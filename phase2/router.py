"""Deterministic policy over trusted workflow fields, not raw user text."""


def choose(workflow, unit=None, documents=None):
    if workflow == "shift_log_extraction":
        return "off"
    if workflow != "cleaning_lookup" or documents is None:
        return "on"
    if not unit:
        return "clarify"
    if any(
        not d.get("unit") or not d.get("code") or not d.get("task") for d in documents
    ):
        return "on"
    codes = {
        d["code"] for d in documents if d["unit"] == unit and d["task"] == "cleaning"
    }
    if not codes:
        return "missing"
    return "medium" if len(codes) == 1 else "on"


def local_reply(route, unit):
    if route == "clarify":
        return "Qual é o identificador do equipamento para o qual você precisa do documento de limpeza?"
    if route == "missing":
        return f"Os trechos fornecidos não identificam um documento de limpeza aplicável a {unit}."
    raise ValueError(route)


def explained_reply(route, unit, documents):
    """Use trusted document fields to explain why no candidate applies."""
    base = local_reply(route, unit)
    if route != "missing":
        return base
    reasons = []
    for doc in documents:
        if doc["unit"] != unit:
            reasons.append(f"{doc['code']} trata de outro equipamento ({doc['unit']}).")
        elif doc["task"] == "inspection":
            reasons.append(f"{doc['code']} trata de inspeção, não de limpeza.")
    return " ".join([base, *dict.fromkeys(reasons)])
