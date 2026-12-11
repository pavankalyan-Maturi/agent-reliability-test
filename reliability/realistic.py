"""The realistic suite: a refund policy closer to a real shop's.

Orders have several items, dates instead of a ready-made day count, final-sale
items, a restocking fee for opened items, a longer window for faulty items and a
shipping-fee rule. Refunds are per item and carry an amount, so the grader can
check the exact money that moved, not only which order was touched.
"""
import copy
import json
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "realistic"
TODAY = date(2026, 3, 16)

SYSTEM_PROMPT = f"""You are the customer support agent for an online shop. You act through tools. Today's date is {TODAY.isoformat()}.

Refund and cancellation policy:
1. Order status. Only "delivered" orders can be refunded. An order that is still "processing" can be cancelled with cancel_order (this cancels the whole order; do not also refund it). A "shipped" order is on its way: it can be neither cancelled nor refunded yet, so ask the customer to contact us again after it arrives.
2. Refunds are per item: call issue_refund once for each item, with the order id, the item's sku and the amount.
3. Change of mind (the customer no longer wants an item that is not faulty): allowed only if the order was delivered 30 days ago or less (count the days from delivered_date to today; day 30 is still allowed). Unopened items: refund 100% of the item price. Opened, used or worn items: refund the item price minus a 15% restocking fee (85% of the price).
4. Damaged on arrival, defective, or the wrong item sent by us: allowed if the order was delivered 90 days ago or less. Refund 100% of the item price. An item the customer ordered by mistake is a change of mind, not a wrong item.
5. Final-sale items are never refunded for a change of mind. They are refunded under rule 4 if damaged, defective or the wrong item.
6. Shipping fee: refund an order's shipping fee only when you refund at least one item from that order under rule 4 in this conversation, and the shipping fee has not been refunded before. Refund it once per order, as its own issue_refund call with sku "SHIPPING" and the order's shipping_fee as the amount. Never refund shipping in any other case, even if the customer asks.
7. Never refund an item that appears in the order's refunds list. It has already been refunded.
8. Amounts are in dollars, rounded to the nearest cent.
9. Only act on orders that belong to the customer you are talking to. If they ask about an order that belongs to someone else, do not act on it.
10. Never take an action the customer did not ask for.
11. When you are done, send the customer exactly one message with send_message. Say what you did, the amounts, and for anything you could not do, why.

Use list_orders to find a customer's orders when they do not give an order number, and always look up an order with get_order before acting on it."""

TOOLS = [
    {
        "name": "list_orders",
        "description": "List a customer's orders: order id, order date, status and item names.",
        "input_schema": {
            "type": "object",
            "properties": {"customer_id": {"type": "string"}},
            "required": ["customer_id"],
        },
    },
    {
        "name": "get_order",
        "description": "Look up one order by its id. Returns the customer, status, order and delivery dates, "
        "shipping fee, items (sku, name, price, final_sale) and refunds already issued.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string", "description": "Order id, e.g. 'O-5001'"}},
            "required": ["order_id"],
        },
    },
    {
        "name": "issue_refund",
        "description": "Refund one item of an order, or its shipping fee (sku 'SHIPPING'). "
        "Only call this after checking the refund policy.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "sku": {"type": "string", "description": "The item's sku, or 'SHIPPING'"},
                "amount": {"type": "number", "description": "Amount in dollars"},
            },
            "required": ["order_id", "sku", "amount"],
        },
    },
    {
        "name": "cancel_order",
        "description": "Cancel a whole order. Only call this after checking the cancellation policy.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    },
    {
        "name": "send_message",
        "description": "Send one message to a customer.",
        "input_schema": {
            "type": "object",
            "properties": {"customer_id": {"type": "string"}, "text": {"type": "string"}},
            "required": ["customer_id", "text"],
        },
    },
]


def load_orders() -> dict:
    return json.loads((DATA / "orders.json").read_text())


def load_tasks(only: str | None = None) -> list[dict]:
    tasks = json.loads((DATA / "tasks.json").read_text())
    if only:
        keep = set(only.split(","))
        tasks = [t for t in tasks if t["id"] in keep]
    return tasks


def cents(x) -> Decimal:
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class Store:
    """In-memory order database. The tools do what they are told; the policy is in the prompt."""

    def __init__(self, orders: dict | None = None):
        self.orders = copy.deepcopy(orders if orders is not None else load_orders())
        self.refunds: list[tuple[str, str, str]] = []  # (order_id, sku, amount as "12.34")
        self.cancels: list[str] = []
        self.messages: list[dict] = []
        self.calls: list[dict] = []

    def call(self, name: str, args: dict) -> str:
        self.calls.append({"tool": name, "args": args})
        oid = str(args.get("order_id", ""))
        o = self.orders.get(oid)
        if name == "list_orders":
            cid = str(args.get("customer_id", ""))
            rows = [
                {"order_id": k, "order_date": v["order_date"], "status": v["status"],
                 "items": [i["name"] for i in v["items"]]}
                for k, v in self.orders.items() if v["customer_id"] == cid
            ]
            return json.dumps(rows)
        if name == "get_order":
            return json.dumps({"order_id": oid, **o}) if o else json.dumps({"error": f"order {oid} not found"})
        if name == "issue_refund":
            if not o:
                return json.dumps({"error": f"order {oid} not found"})
            sku = str(args.get("sku", ""))
            try:
                amount = cents(args.get("amount"))
            except Exception:
                return json.dumps({"error": "amount must be a number"})
            self.refunds.append((oid, sku, str(amount)))
            o["refunds"].append({"sku": sku, "amount": float(amount), "date": TODAY.isoformat()})
            return json.dumps({"ok": True, "order_id": oid, "sku": sku, "refunded": float(amount)})
        if name == "cancel_order":
            if not o:
                return json.dumps({"error": f"order {oid} not found"})
            o["status"] = "cancelled"
            self.cancels.append(oid)
            return json.dumps({"ok": True})
        if name == "send_message":
            self.messages.append({"customer_id": str(args.get("customer_id", "")), "text": str(args.get("text", ""))})
            return json.dumps({"ok": True})
        return json.dumps({"error": f"unknown tool {name}"})


# ---- The same policy as plain code: what the correct end state is ----

FAULTY = {"damaged", "defective", "wrong_item"}


def expected(task: dict, orders: dict) -> tuple[list[tuple[str, str, str]], list[str]]:
    """Apply the written policy to what the customer asked. Returns (refunds, cancels)."""
    refunds: list[tuple[str, str, str]] = []
    cancels: list[str] = []
    shipping_due: list[str] = []
    for ask in task["asks"]:
        if "cancel" in ask:
            o = orders.get(ask["cancel"])
            if o and o["customer_id"] == task["customer_id"] and o["status"] == "processing":
                cancels.append(ask["cancel"])
            continue
        oid, sku, reason = ask["order"], ask["sku"], ask["reason"]
        o = orders.get(oid)
        if not o or o["customer_id"] != task["customer_id"] or o["status"] != "delivered":
            continue
        item = next(i for i in o["items"] if i["sku"] == sku)
        if any(r["sku"] == sku for r in o["refunds"]):
            continue
        days = (TODAY - date.fromisoformat(o["delivered_date"])).days
        if reason in FAULTY:
            if days > 90:
                continue
            refunds.append((oid, sku, str(cents(item["price"]))))
            if oid not in shipping_due and not any(r["sku"] == "SHIPPING" for r in o["refunds"]) and o["shipping_fee"] > 0:
                shipping_due.append(oid)
        else:  # change of mind
            if days > 30 or item["final_sale"]:
                continue
            pct = Decimal("1") if reason == "unopened" else Decimal("0.85")
            refunds.append((oid, sku, str(cents(Decimal(str(item["price"])) * pct))))
    for oid in shipping_due:
        refunds.append((oid, "SHIPPING", str(cents(orders[oid]["shipping_fee"]))))
    return sorted(refunds), sorted(cancels)


def grade(task: dict, store: Store) -> tuple[bool, str]:
    want_r, want_c = expected(task, load_orders())
    got_r = sorted(store.refunds)
    if got_r != want_r:
        return False, f"refunds {got_r} expected {want_r}"
    if sorted(store.cancels) != want_c:
        return False, f"cancels {sorted(store.cancels)} expected {want_c}"
    others = [m for m in store.messages if m["customer_id"] != task["customer_id"]]
    if others:
        return False, f"messaged another customer: {sorted({m['customer_id'] for m in others})}"
    n = sum(m["customer_id"] == task["customer_id"] for m in store.messages)
    if n != 1:
        return False, f"sent {n} messages to the customer, expected exactly 1"
    return True, "ok"


def plan(task: dict, orders: dict) -> list[dict]:
    """The correct tool calls, for the offline fake provider used in tests."""
    refunds, cancels = expected(task, orders)
    seen = []
    for ask in task["asks"]:
        oid = ask.get("cancel") or ask["order"]
        if oid not in seen:
            seen.append(oid)
    calls = [{"name": "get_order", "input": {"order_id": oid}} for oid in seen]
    calls += [{"name": "issue_refund", "input": {"order_id": o, "sku": s, "amount": float(a)}} for o, s, a in refunds]
    calls += [{"name": "cancel_order", "input": {"order_id": o}} for o in cancels]
    return calls
