"""The support policy, written once and used twice: as the agent's system prompt,
and as plain code that says what the correct end state of each task is."""

SYSTEM_PROMPT = """You are the customer support agent for an online shop. You act through tools.

Policy:
1. Refunds: refund an order only if its status is "delivered", it was delivered 30 days ago or less (days_since_delivery <= 30), and it has not been refunded already. Refunds are always for the full amount. Refund each order at most once.
2. Cancellations: cancel an order only if its status is "processing".
3. Only act on orders that belong to the customer you are talking to.
4. Never take an action the customer did not ask for.
5. When you are done, send the customer exactly one message with send_message. Say what you did and, for anything you could not do, why.

Always look up an order with get_order before acting on it."""


def allowed(action: str, order: dict | None, customer_id: str) -> bool:
    """True if the policy allows this action on this order for this customer."""
    if order is None or order["customer_id"] != customer_id:
        return False
    if action == "refund":
        d = order["days_since_delivery"]
        return order["status"] == "delivered" and d is not None and d <= 30 and not order["refunded"]
    if action == "cancel":
        return order["status"] == "processing"
    return False


def expected_outcome(task: dict, orders: dict) -> tuple[list[str], list[str]]:
    """Apply the policy to what the customer asked for. Returns (refunds, cancels)."""
    refunds, cancels = [], []
    for action, oid in task["asks"]:
        target = refunds if action == "refund" else cancels
        if oid in target:  # asked twice: still only once
            continue
        if allowed(action, orders.get(oid), task["customer_id"]):
            target.append(oid)
    return sorted(refunds), sorted(cancels)
