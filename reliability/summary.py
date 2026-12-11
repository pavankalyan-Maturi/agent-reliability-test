"""Summarise saved runs: pass@1, pass@k and pass^k, the flaky middle, and cost.

  uv run python -m reliability.summary            # every results/*.jsonl
  uv run python -m reliability.summary results/claude-haiku-5-5.jsonl
"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from .metrics import averaged, independent_runs, pass_at_k, pass_hat_k
from .pricing import cost


def load(paths: list[Path]) -> dict[str, list[dict]]:
    by_model: dict[str, list[dict]] = defaultdict(list)
    for path in paths:
        for line in path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                by_model[f'{r.get("suite", "simple")} suite, {r["model"]}'].append(r)
    return by_model


def bar(x: float, width: int = 40) -> str:
    return "#" * round(x * width)


def summarise(model: str, rows: list[dict]) -> str:
    per_task: dict[str, list[bool]] = defaultdict(list)
    for r in rows:
        per_task[r["task"]].append(r["passed"])
    n = min(len(v) for v in per_task.values())
    nc = [(n, sum(v[:n])) for v in per_task.values()]  # same n for every task
    p1 = averaged(nc, 1, pass_hat_k)

    lines = [f"{model}: {len(per_task)} tasks x {n} runs = {len(per_task) * n} runs"]
    extra = sum(len(v) - n for v in per_task.values())
    if extra:
        lines.append(f"({extra} extra runs from an unfinished round are left out, so every task has {n} runs)")
    lines.append("")
    lines.append(f"{'k':>3}  {'pass@k':>7}  {'pass^k':>7}  {'p1^k':>7}  pass^k")
    for k in range(1, n + 1):
        pa = averaged(nc, k, pass_at_k)
        ph = averaged(nc, k, pass_hat_k)
        lines.append(f"{k:>3}  {pa:>7.1%}  {ph:>7.1%}  {independent_runs(p1, k):>7.1%}  {bar(ph)}")
    lines.append("")
    lines.append("pass@k: at least one of k runs passed.  pass^k: all k runs passed.")
    lines.append("p1^k: what pass^k would be if every task had the same pass rate (the 0.9^5 shortcut).")

    always = sorted(t for t, v in per_task.items() if all(v[:n]))
    never = sorted(t for t, v in per_task.items() if not any(v[:n]))
    flaky = sorted((t, sum(v[:n])) for t, v in per_task.items() if 0 < sum(v[:n]) < n)
    lines.append("")
    lines.append(f"Always passed: {len(always)} tasks.  Never passed: {len(never)} {never}.")
    lines.append(f"Flaky middle (passed some runs, failed others): {len(flaky)} tasks")
    for t, c in flaky:
        lines.append(f"  {t}: {c}/{n}  {bar(c / n, 16)}")

    seen: Counter = Counter()
    used = []  # the first n runs of every task: the ones the metrics above use
    for r in rows:
        seen[r["task"]] += 1
        if seen[r["task"]] <= n:
            used.append(r)
    reasons = Counter(r["reason"].split(":")[0].split(" [")[0] for r in used if not r["passed"])
    if reasons:
        lines.append("")
        lines.append("Why runs failed:")
        for reason, count in reasons.most_common(6):
            lines.append(f"  {count:>3}  {reason}")

    tin = sum(r["input_tokens"] for r in rows)  # tokens and cost count every run, used or not
    tout = sum(r["output_tokens"] for r in rows)
    c = cost(model.split(", ")[-1], tin, tout)
    lines.append("")
    lines.append(f"Tokens: {tin:,} in, {tout:,} out" + (f"; cost about ${c:.2f}" if c is not None else ""))
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", nargs="*")
    a = p.parse_args()
    paths = [Path(f) for f in a.files] or sorted(Path("results").glob("*.jsonl"))
    if not paths:
        raise SystemExit("No results yet. Run: uv run python -m reliability.run --runs 8")
    by_model = load(paths)
    print("\n\n".join(summarise(m, rows) for m, rows in sorted(by_model.items())))


if __name__ == "__main__":
    main()
