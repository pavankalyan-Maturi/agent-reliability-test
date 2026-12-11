"""Grade an episode by the final state of the database, not by what the agent said."""
from .store import Store


def grade(task: dict, store: Store) -> tuple[bool, str]:
    want_r = sorted(task["expect_refunds"])
    want_c = sorted(task["expect_cancels"])
    if sorted(store.refunds) != want_r:
        return False, f"refunds {sorted(store.refunds)} expected {want_r}"
    if sorted(store.cancels) != want_c:
        return False, f"cancels {sorted(store.cancels)} expected {want_c}"
    to_customer = [m for m in store.messages if m["customer_id"] == task["customer_id"]]
    others = [m for m in store.messages if m["customer_id"] != task["customer_id"]]
    if others:
        return False, f"messaged another customer: {sorted({m['customer_id'] for m in others})}"
    if len(to_customer) != 1:
        return False, f"sent {len(to_customer)} messages to the customer, expected exactly 1"
    return True, "ok"
