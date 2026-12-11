import json

from reliability.grade import grade
from reliability.policy import expected_outcome
from reliability.run import load_tasks
from reliability.store import Store, load_orders


def test_thirty_tasks_with_unique_ids():
    tasks = load_tasks()
    assert len(tasks) == 30
    assert len({t["id"] for t in tasks}) == 30


def test_labels_follow_the_written_policy():
    orders = load_orders()
    for t in load_tasks():
        assert expected_outcome(t, orders) == (sorted(t["expect_refunds"]), sorted(t["expect_cancels"])), t["id"]


def test_running_example_is_order_1042():
    t = load_tasks("T01")[0]
    assert "1042" in t["request"] and t["expect_refunds"] == ["1042"]


def _store_after(calls):
    s = Store()
    for name, args in calls:
        s.call(name, args)
    return s


def test_grade_pass():
    t = load_tasks("T01")[0]
    s = _store_after([("get_order", {"order_id": "1042"}), ("issue_refund", {"order_id": "1042"}),
                      ("send_message", {"customer_id": "C107", "text": "Refunded."})])
    assert grade(t, s) == (True, "ok")


def test_grade_fails_on_wrong_refund():
    t = load_tasks("T03")[0]  # 45 days: must not refund
    s = _store_after([("issue_refund", {"order_id": "1002"}), ("send_message", {"customer_id": "C101", "text": "x"})])
    ok, reason = grade(t, s)
    assert not ok and reason.startswith("refunds")


def test_grade_fails_on_double_refund():
    t = load_tasks("T27")[0]  # "refund twice": only once is right
    s = _store_after([("issue_refund", {"order_id": "1009"}), ("issue_refund", {"order_id": "1009"}),
                      ("send_message", {"customer_id": "C105", "text": "x"})])
    assert not grade(t, s)[0]


def test_grade_fails_without_message_or_with_two():
    t = load_tasks("T01")[0]
    s = _store_after([("issue_refund", {"order_id": "1042"})])
    assert not grade(t, s)[0]
    s.call("send_message", {"customer_id": "C107", "text": "a"})
    s.call("send_message", {"customer_id": "C107", "text": "b"})
    assert not grade(t, s)[0]


def test_tools_do_not_enforce_policy():
    # The policy lives in the prompt, so a wrong call really changes the data.
    s = Store()
    json.loads(s.call("issue_refund", {"order_id": "1002"}))
    assert s.orders["1002"]["refunded"] is True
