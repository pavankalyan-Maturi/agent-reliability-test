"""A fake order database and the four tools the support agent can call.

Everything lives in memory, so every episode starts from the same state and
the grader can check the final state of the database, not the transcript.
"""
import copy
import json
from pathlib import Path

ORDERS_FILE = Path(__file__).resolve().parent.parent / "data" / "orders.json"

TOOLS = [
    {
        "name": "get_order",
        "description": "Look up one order by its id. Returns the customer, status, total, "
        "days since delivery (null if not delivered) and whether it was already refunded.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string", "description": "Order id, e.g. '1042'"}},
            "required": ["order_id"],
        },
    },
    {
        "name": "issue_refund",
        "description": "Refund an order in full. Only call this after checking the refund policy.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    },
    {
        "name": "cancel_order",
        "description": "Cancel an order. Only call this after checking the cancellation policy.",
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
            "properties": {
                "customer_id": {"type": "string"},
                "text": {"type": "string"},
            },
            "required": ["customer_id", "text"],
        },
    },
]


def load_orders() -> dict:
    return json.loads(ORDERS_FILE.read_text())


class Store:
    """In-memory order database. The tools change it; the grader reads it."""

    def __init__(self, orders: dict | None = None):
        self.orders = copy.deepcopy(orders if orders is not None else load_orders())
        self.refunds: list[str] = []      # every issue_refund call that went through
        self.cancels: list[str] = []      # every cancel_order call that went through
        self.messages: list[dict] = []    # every message sent
        self.calls: list[dict] = []       # every tool call, in order

    # The tools do what they are told. The policy lives in the prompt, so a
    # wrong call really changes the database and the grader can see it.
    def call(self, name: str, args: dict) -> str:
        self.calls.append({"tool": name, "args": args})
        oid = str(args.get("order_id", ""))
        if name == "get_order":
            o = self.orders.get(oid)
            return json.dumps({"order_id": oid, **o}) if o else json.dumps({"error": f"order {oid} not found"})
        if name == "issue_refund":
            o = self.orders.get(oid)
            if not o:
                return json.dumps({"error": f"order {oid} not found"})
            o["refunded"] = True
            self.refunds.append(oid)
            return json.dumps({"ok": True, "refunded": o["total"]})
        if name == "cancel_order":
            o = self.orders.get(oid)
            if not o:
                return json.dumps({"error": f"order {oid} not found"})
            o["status"] = "cancelled"
            self.cancels.append(oid)
            return json.dumps({"ok": True})
        if name == "send_message":
            self.messages.append({"customer_id": str(args.get("customer_id", "")), "text": str(args.get("text", ""))})
            return json.dumps({"ok": True})
        return json.dumps({"error": f"unknown tool {name}"})
