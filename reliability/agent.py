"""Run one task once: a plain tool-use loop against the fake order database."""
from .grade import grade
from .policy import SYSTEM_PROMPT
from .store import TOOLS, Store

MAX_TURNS = 12


def run_episode(provider, task: dict, orders: dict | None = None) -> dict:
    store = Store(orders)
    if hasattr(provider, "start"):
        provider.start(task, store.orders)
    user = f"Customer {task['customer_id']} writes: {task['request']}"
    messages: list = [{"role": "user", "content": user}]
    tin = tout = turns = 0
    stopped = "max_turns"
    for turns in range(1, MAX_TURNS + 1):
        t = provider.turn(SYSTEM_PROMPT, messages, TOOLS)
        tin += t.input_tokens
        tout += t.output_tokens
        calls = [b for b in t.blocks if b["type"] == "tool_use"]
        messages.append({"role": "assistant", "content": t.raw})
        if not calls:
            stopped = "end_turn"
            break
        results = [
            {"type": "tool_result", "tool_use_id": c["id"], "content": store.call(c["name"], c["input"])}
            for c in calls
        ]
        messages.append({"role": "user", "content": results})
    passed, reason = grade(task, store)
    return {
        "task": task["id"],
        "passed": passed,
        "reason": reason,
        "turns": turns,
        "stopped": stopped,
        "input_tokens": tin,
        "output_tokens": tout,
        "calls": store.calls,
        "messages_sent": store.messages,
    }
