"""Print one saved run: the request, every tool call, the message sent, and the grade.

  uv run python -m reliability.show results/realistic-claude-haiku-4-5.jsonl R16
  uv run python -m reliability.show results/realistic-claude-haiku-4-5.jsonl R16 --run 2
"""
import argparse
import json
from pathlib import Path

from .suites import SUITES


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file")
    p.add_argument("task")
    p.add_argument("--run", type=int, default=None, help="default: the first failed run, else run 1")
    a = p.parse_args()
    rows = [json.loads(l) for l in Path(a.file).read_text().splitlines() if l.strip()]
    rows = [r for r in rows if r["task"] == a.task]
    if not rows:
        raise SystemExit(f"no runs of {a.task} in {a.file}")
    if a.run is not None:
        r = next(r for r in rows if r["run"] == a.run)
    else:
        r = next((r for r in rows if not r["passed"]), rows[0])
    suite = SUITES[r.get("suite", "simple")]
    task = suite.load_tasks(a.task)[0]
    passed = sum(x["passed"] for x in rows)
    print(f"{a.task}, run {r['run']} of {r['model']} ({passed}/{len(rows)} runs of this task passed)")
    print(f"\nCustomer {task['customer_id']}: {task['request']}\n")
    for c in r["calls"]:
        if c["tool"] == "send_message":
            print(f"  send_message ->\n    " + c["args"].get("text", "").replace("\n", "\n    "))
        else:
            print(f"  {c['tool']}({', '.join(f'{k}={v}' for k, v in c['args'].items())})")
    if not any(c["tool"] == "send_message" for c in r["calls"]):
        print("  (no message sent: the agent stopped without send_message)")
    print(f"\nGrade: {'PASS' if r['passed'] else 'FAIL'}  {'' if r['passed'] else r['reason']}")


if __name__ == "__main__":
    main()
