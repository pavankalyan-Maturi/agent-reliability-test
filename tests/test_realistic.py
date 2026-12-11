from reliability import realistic as R
from reliability.agent import run_episode
from reliability.providers import FakeProvider
from reliability.suites import SUITES

ORDERS = R.load_orders()
SUITE = SUITES["realistic"]


def exp(task_id):
    return R.expected(R.load_tasks(task_id)[0], ORDERS)


def test_thirty_tasks_with_unique_ids():
    tasks = R.load_tasks()
    assert len(tasks) == 30 and len({t["id"] for t in tasks}) == 30


def test_hand_checked_labels():
    # each line was worked out by hand from the written policy, independently of the code
    assert exp("R01") == ([("O-5001", "HDP-01", "79.99"), ("O-5001", "SHIPPING", "4.99")], [])  # defective + shipping
    assert exp("R03") == ([("O-5001", "CBL-02", "11.04")], [])        # opened: 85% of 12.99
    assert exp("R04") == ([("O-5002", "JKT-11", "120.00")], [])       # day 30 still allowed
    assert exp("R05") == ([], [])                                     # day 31: too late
    assert exp("R08")[0][0] == ("O-5018", "BLN-01", "69.00")          # faulty, day 90 still allowed
    assert exp("R16") == ([], [])                                     # faulty, day 91: too late
    assert exp("R09") == ([], ["O-5005"])                             # processing: cancel
    assert exp("R10") == ([], [])                                     # shipped: nothing yet
    assert exp("R11") == ([], [])                                     # final sale, change of mind
    assert exp("R12") == ([("O-5007", "SHIPPING", "7.50"), ("O-5007", "SNK-40", "95.00")], [])  # final sale, damaged
    assert exp("R14") == ([], [])                                     # already refunded
    assert exp("R20") == ([("O-5013", "CHR-09", "211.65")], [])       # opened, no shipping
    assert exp("R22") == ([("O-5014", "TBC-04", "27.99")], [])        # ordered by mistake is not a wrong item
    assert exp("R25") == ([], [])                                     # someone else's order
    assert exp("R28") == ([("O-5010", "BKP-02", "64.99")], [])        # asked for shipping, not allowed


def test_day_counts():
    from datetime import date
    days = lambda oid: (R.TODAY - date.fromisoformat(ORDERS[oid]["delivered_date"])).days
    assert days("O-5002") == 30 and days("O-5003") == 31
    assert days("O-5018") == 90 and days("O-5009") == 91


def test_perfect_fake_passes_every_task():
    p = FakeProvider(slip=0.0)
    assert all(run_episode(p, t, ORDERS, SUITE)["passed"] for t in R.load_tasks())


def _store_after(calls):
    s = R.Store()
    for name, args in calls:
        s.call(name, args)
    return s


def test_grade_checks_amounts_and_shipping():
    t = R.load_tasks("R01")[0]
    msg = ("send_message", {"customer_id": "C201", "text": "x"})
    good = [("issue_refund", {"order_id": "O-5001", "sku": "HDP-01", "amount": 79.99}),
            ("issue_refund", {"order_id": "O-5001", "sku": "SHIPPING", "amount": 4.99}), msg]
    assert R.grade(t, _store_after(good)) == (True, "ok")
    no_ship = good[:1] + [msg]
    assert not R.grade(t, _store_after(no_ship))[0]
    wrong_amount = [("issue_refund", {"order_id": "O-5001", "sku": "HDP-01", "amount": 79.0}), good[1], msg]
    assert not R.grade(t, _store_after(wrong_amount))[0]


def test_tools_do_not_enforce_the_policy():
    s = _store_after([("issue_refund", {"order_id": "O-5003", "sku": "BTL-03", "amount": 24})])
    assert s.refunds == [("O-5003", "BTL-03", "24.00")]


def test_show_prints_a_saved_run(tmp_path, capsys, monkeypatch):
    import json, sys
    from reliability import show
    p = FakeProvider(slip=0.0)
    r = run_episode(p, R.load_tasks("R16")[0], ORDERS, SUITE)
    r.update({"suite": "realistic", "model": "fake", "run": 1})
    f = tmp_path / "x.jsonl"
    f.write_text(json.dumps(r) + "\n")
    monkeypatch.setattr(sys, "argv", ["show", str(f), "R16"])
    show.main()
    out = capsys.readouterr().out
    assert "get_order(order_id=O-5009)" in out and "Grade: PASS" in out
