import json

from reliability.agent import run_episode
from reliability.providers import FakeProvider
from reliability.run import load_tasks
from reliability.store import load_orders
from reliability.summary import load, summarise


def test_perfect_agent_passes_every_task():
    p = FakeProvider(slip=0.0)
    orders = load_orders()
    assert all(run_episode(p, t, orders)["passed"] for t in load_tasks())


def test_slipping_agent_shows_the_gap(tmp_path):
    p = FakeProvider(slip=0.2, seed=1)
    orders = load_orders()
    out = tmp_path / "fake.jsonl"
    with out.open("w") as f:
        for run in range(1, 9):
            for t in load_tasks():
                r = run_episode(p, t, orders)
                r.update({"model": "fake", "run": run})
                f.write(json.dumps(r) + "\n")
    text = summarise("fake", load([out])["simple suite, fake"])
    assert "30 tasks x 8 runs" in text
    assert "Flaky middle" in text
    # with mistakes in about 20% of runs, pass^8 must sit far below pass@1
    rows = [l for l in text.splitlines() if l.strip().startswith(("1 ", "8 "))]
    p1 = float(rows[0].split()[2].rstrip("%"))
    p8 = float(rows[1].split()[2].rstrip("%"))
    assert p8 < p1 - 30
