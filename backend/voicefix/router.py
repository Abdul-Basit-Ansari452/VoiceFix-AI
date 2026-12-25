import re

from .schemas import Candidate, Result


def speech_checks(text: str, t: Candidate, c: dict) -> list[str]:
    ids = ["QB-" + x for x in re.findall(r"(?<!\d)(\d{4})(?!\d)", text)]
    problems = []
    actions = {
        "track_order": r"\b(?:track|status|where is|کہاں)\b",
        "cancel_order": r"\b(?:cancel|کینسل|منسوخ)\b",
        "modify_order": r"\b(?:modify|change|update|بدل)\b",
        "request_refund": r"\b(?:refund|ری فنڈ)\b",
        "create_order": r"\b(?:place (?:a|an|my) order|order me)\b",
    }
    if any(
        intent != t.intent and re.search(pattern, text, re.IGNORECASE)
        for intent, pattern in actions.items()
    ):
        problems.append("conflicting action")
    if t.order_id and t.order_id not in ids:
        ordinal = re.search(r"\b(first|second|third)\s+order\b", text, re.IGNORECASE)
        previous = (c.get("previous") or {}).get("order_id")
        explicit_reference = previous == t.order_id and re.search(
            r"\b(it|that order|same order|اسے)\b", text, re.IGNORECASE
        )
        if re.search(r"\d", text) or not (ordinal or explicit_reference):
            problems.append("unverified order ID")
    if ids and set(ids) - set(t.excluded_order_ids) - {t.order_id}:
        problems.append("conflicting spoken order ID")
    # Remove only exclusions whose literal target can be verified independently.
    exclusions = set()

    def excluded(match: re.Match) -> str:
        ref = match.group(1).lower()
        if ref.isdigit():
            exclusions.add("QB-" + ref)
        else:
            index = ["first", "second", "third"].index(ref)
            if index < len(c["orders"]):
                exclusions.add(c["orders"][index]["order_id"])
            else:
                problems.append("unknown excluded order")
        return " "

    rest = re.sub(
        r"\b(?:not|except)\s+(?:the\s+)?(?:order\s+)?(?:qb[- ]?)?(\d{4}|first|second|third)\b",
        excluded,
        text,
        flags=re.IGNORECASE,
    )
    if exclusions - set(t.excluded_order_ids) or t.order_id in exclusions:
        problems.append("missing exclusion")
    if re.search(
        r"\b(?:do not|don't|never|don’t|not)\s+(?:cancel|modify|order|refund|change)\b",
        text,
        re.IGNORECASE,
    ):
        problems.append("negated action")
    if re.search(
        r"\b(not|never|don't|don’t|mat|nahi[n]?|نہیں|مت|except)\b", rest, re.IGNORECASE
    ):
        problems.append("unresolved negation")
    for n, ordinal in enumerate(["first", "second", "third"]):
        if re.search(r"\b" + ordinal + r"\s+order\b", rest, re.IGNORECASE):
            if n >= len(c["orders"]) or t.order_id != c["orders"][n]["order_id"]:
                problems.append("conflicting ordinal order reference")
    return list(dict.fromkeys(problems))


def route(r: Result) -> str:
    if r.status != "clarification_required":
        return ""
    if "ineligible order status" in r.ambiguities:
        return ""
    return (
        "Check exact order digits and exclusions"
        if any("order" in a for a in r.ambiguities)
        else "Check unclear items, quantities, options and corrections"
    )


def conflicts(a: Candidate, b: Candidate) -> list[str]:
    out = []
    if a.intent != b.intent:
        out.append("conflicting intent")
    if a.order_id and a.order_id != b.order_id:
        out.append("conflicting order ID")
    if set(a.excluded_order_ids) != set(b.excluded_order_ids):
        out.append("conflicting exclusions")
    if a.items and len(a.items) != len(b.items):
        out.append("conflicting item count")
    for x, y in zip(a.items, b.items):
        for key, value in x.model_dump().items():
            if value is not None and value != getattr(y, key):
                out.append("conflicting " + key)
    return out


def question(problems: list[str]) -> str:
    why = " ".join(problems)
    if "conflicting action" in why:
        return "Which single action should I take? Please repeat it with the exact order or item details."
    if "negation" in why or "exclu" in why:
        return "Which action do you want, and which order should stay unchanged?"
    if "order" in why:
        return "Which eligible order do you mean? Please give the exact ID and action."
    if "quantity" in why:
        return "How many of each item would you like?"
    return "Please restate your action, including the item, quantity, size and any changes."


def reconcile(first: Result, second: Result, c: dict) -> None:
    a, b = first.transaction, second.transaction
    if not a or not b:
        return
    problems = conflicts(a, b) + speech_checks(first.transcript, b, c)
    if (
        b.order_id
        and not a.order_id
        and b.order_id.split("-")[-1] not in first.transcript
    ):
        problems.append("unverified order ID")
    if b.items and not a.items:
        problems.append("unverified new items")
    for x, y in zip(a.items, b.items):
        if any(v is None for v in x.model_dump().values()):
            problems.append("unverified item details")
    if problems:
        second.status = "clarification_required"
        second.order_status = None
        second.ambiguities = list(
            dict.fromkeys(first.ambiguities + second.ambiguities + problems)
        )
        second.clarification_question = question(second.ambiguities)
