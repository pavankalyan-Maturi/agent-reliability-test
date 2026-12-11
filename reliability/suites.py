"""Two task suites that share the same agent loop, metrics and summary.

simple:    one item per order, a ready-made day count, five policy rules.
realistic: several items per order, dates, final-sale items, a restocking fee,
           a longer window for faulty items and a shipping-fee rule.
"""
from dataclasses import dataclass
from typing import Callable

from . import realistic
from .grade import grade as simple_grade
from .policy import SYSTEM_PROMPT as SIMPLE_PROMPT
from .policy import expected_outcome
from .store import TOOLS as SIMPLE_TOOLS
from .store import Store as SimpleStore
from .store import load_orders as simple_orders


@dataclass(frozen=True)
class Suite:
    name: str
    system: str
    tools: list
    load_tasks: Callable
    load_orders: Callable
    new_store: Callable
    grade: Callable
    plan: Callable  # correct tool calls, for the offline fake provider


def _simple_tasks(only=None):
    from .run import load_tasks
    return load_tasks(only)


def _simple_plan(task, orders):
    refunds, cancels = expected_outcome(task, orders)
    calls = [{"name": "get_order", "input": {"order_id": oid}} for _, oid in task["asks"]]
    calls += [{"name": "issue_refund", "input": {"order_id": o}} for o in refunds]
    calls += [{"name": "cancel_order", "input": {"order_id": o}} for o in cancels]
    return calls


SUITES = {
    "simple": Suite("simple", SIMPLE_PROMPT, SIMPLE_TOOLS, _simple_tasks, simple_orders,
                    SimpleStore, simple_grade, _simple_plan),
    "realistic": Suite("realistic", realistic.SYSTEM_PROMPT, realistic.TOOLS, realistic.load_tasks,
                       realistic.load_orders, realistic.Store, realistic.grade, realistic.plan),
}
