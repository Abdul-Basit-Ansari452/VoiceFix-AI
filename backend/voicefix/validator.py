from .schemas import Transaction


def issues(t: Transaction, c: dict) -> list[str]:
    errors = []
    orders = {
        o["order_id"]: o
        for o in c["orders"]
        if c.get("customer_id") and o.get("customer_id") == c["customer_id"]
    }
    if t.intent == "unsupported":
        return ["unsupported"]
    if t.intent != "create_order":
        if not t.order_id or not t.order_id.strip():
            errors.append("missing order ID")
        elif t.order_id not in orders:
            errors.append("unknown order ID")
        elif t.intent != "track_order" and orders[t.order_id]["status"] not in c.get(
            "policies", {}
        ).get(t.intent, []):
            errors.append("ineligible order status")
    elif t.order_id:
        errors.append("unexpected order ID")
    if t.order_id in t.excluded_order_ids:
        errors.append("excluded order")
    if t.intent in ("create_order", "modify_order"):
        if not t.items:
            errors.append("missing items")
    elif t.items:
        errors.append("unexpected items")
    products = {p["product_id"]: p for p in c["products"]}
    for i in t.items:
        p = products.get(i.product_id)
        if type(i.quantity) is not int or i.quantity < 1:
            errors.append("invalid quantity")
        if not p:
            errors.append("unknown product")
        elif i.size not in p["available_sizes"]:
            errors.append("invalid size")
        elif set(i.modifications) - set(p["available_modifications"]) or {
            "Extra spicy",
            "Less spicy",
        } <= set(i.modifications):
            errors.append("invalid modifications")
    return errors
