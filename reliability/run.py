"""Run every task several times and save one JSON line per run.

Examples:
  uv run python -m reliability.run --suite realistic --model claude-haiku-5-5 --runs 8
  uv run python -m reliability.run --suite simple --runs 8
"""
import argparse
import json
import time
from pathlib import Path

from .agent import run_episode
from .providers import make_provider

TASKS_FILE = Path(__file__).resolve().parent.parent / "data" / "tasks.json"


def load_tasks(only: str | None = None) -> list[dict]:
    tasks = json.loads(TASKS_FILE.read_text())
    if only:
        keep = set(only.split(","))
        tasks = [t for t in tasks if t["id"] in keep]
    return tasks


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--suite", choices=["simple", "realistic"], default="realistic")
    p.add_argument("--provider", choices=["anthropic", "fake"], default="anthropic")
    p.add_argument("--model", default="claude-haiku-5-5")
    p.add_argument("--runs", type=int, default=8, help="runs per task")
    p.add_argument("--tasks", default=None, help="comma-separated task ids (default: all)")
    p.add_argument("--out", default=None, help="default: results/<suite>-<model>.jsonl")
    p.add_argument("--slip", type=float, default=0.1, help="fake provider only: chance of a mistake per run")
    a = p.parse_args()

    if a.provider == "fake":
        a.model = "fake"
    provider = make_provider(a.provider, a.model, slip=a.slip)
    from .suites import SUITES

    suite = SUITES[a.suite]
    tasks = suite.load_tasks(a.tasks)
    orders = suite.load_orders()
    out = Path(a.out or f"results/{a.suite}-{a.model}.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)

    passed = total = 0
    with out.open("a") as f:
        for run in range(1, a.runs + 1):
            for t in tasks:
                r = run_episode(provider, t, orders, suite)
                r.update({"suite": a.suite, "model": a.model, "run": run, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
                f.write(json.dumps(r) + "\n")
                f.flush()
                passed += r["passed"]
                total += 1
                mark = "pass" if r["passed"] else f"FAIL ({r['reason']})"
                print(f"run {run} {t['id']}: {mark}", flush=True)
    print(f"\n{passed}/{total} runs passed. Saved to {out}")


if __name__ == "__main__":
    main()
