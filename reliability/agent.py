"""Run one task once: a plain tool-use loop against the fake order database."""

MAX_TURNS = 12


def run_episode(provider, task: dict, orders: dict | None = None, suite=None) -> dict:
    if suite is None:
        from .suites import SUITES
        suite = SUITES["simple"]
    store = suite.new_store(orders)
    if hasattr(provider, "start"):
        provider.start(task, store.orders, suite)
    user = f"Customer {task['customer_id']} writes: {task['request']}"
    messages: list = [{"role": "user", "content": user}]
    tin = tout = turns = 0
    stopped = "max_turns"
    for turns in range(1, MAX_TURNS + 1):
        t = provider.turn(suite.system, messages, suite.tools)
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
    passed, reason = suite.grade(task, store)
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
