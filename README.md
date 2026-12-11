# Agent reliability test: pass once vs pass every time

A small support agent gets 30 customer requests. Each request runs 8 times. Every run is graded by the final state of a fake order database, not by what the agent says it did. The summary reports:

- **pass@1**: the average chance that one run succeeds
- **pass@k**: at least one of k runs succeeds
- **pass^k** ("pass hat k"): all k runs succeed, which is what customers feel because each one gets a single run
- the **flaky middle**: tasks that pass in some runs and fail in others

This repository supports a video proposal for the Jam with AI channel: "AI Agent Reliability: 5 Concepts Explained in 11 Minutes".

## The agent

- **Tools:** `get_order`, `issue_refund`, `cancel_order`, `send_message`. The tools do not enforce the policy; the agent has to follow it.
- **Policy (system prompt):** refund only delivered orders within 30 days that are not already refunded, once and in full; cancel only orders that are still processing; act only on the requesting customer's orders; take no action the customer did not ask for; send exactly one message at the end.
- **Data:** 25 orders (`data/orders.json`) and 30 tasks (`data/tasks.json`), including edge cases such as day 30 vs day 31, an order that is already refunded, and an order that belongs to another customer.
- **Grading (`reliability/grade.py`):** a run passes only if the refunds and cancellations match the expected outcome exactly, and the customer received exactly one message and nobody else did.

## Setup

Requires Python 3.10+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/pavankalyan-Maturi/agent-reliability-test
cd agent-reliability-test
uv sync
uv run pytest            # 16 offline tests, no API key needed
```

Offline dry run with a scripted fake agent (no key, no cost):

```bash
uv run python -m reliability.run --provider fake --runs 8 --out results/fake.jsonl
uv run python -m reliability.summary results/fake.jsonl
```

Real run against Claude Haiku 5.5 (30 tasks x 8 runs, well under $1):

```bash
export ANTHROPIC_API_KEY=...            # PowerShell: $env:ANTHROPIC_API_KEY="..."
uv run python -m reliability.run --model claude-haiku-5-5 --runs 8
uv run python -m reliability.summary
```

The same run also happens in GitHub Actions when a commit message contains `[run-experiment]` (it reads `experiment.json` and commits the results to `results/`). The key is stored as the `ANTHROPIC_API_KEY` repository secret.

## Expected output

`reliability.summary` prints a table like this (the numbers below are a placeholder layout; the measured ones are in `results/summary.txt`):

```
claude-haiku-5-5: 30 tasks x 8 runs = 240 runs

  k   pass@k   pass^k     p1^k  pass^k
  1    ..%      ..%       ..%   ####...
  8    ..%      ..%       ..%   ##...

Always passed: .. tasks.  Never passed: .. [...]
Flaky middle (passed some runs, failed others): .. tasks
```

pass@k can only rise with k and pass^k can only fall. If every task always passed or always failed, pass^k would equal pass@1: the gap measures flakiness, not ability.

## How the metrics are computed

For a task with n runs and c successes (standard unbiased estimators, averaged over tasks):

- pass@k = 1 - C(n-c, k) / C(n, k)
- pass^k = C(c, k) / C(n, k)

`p1^k` in the table is the shortcut that assumes every task has the same success rate and runs are independent (for example 0.9^5 = 59%).

## What was tested

- `tests/test_metrics.py`: the estimators, 0.9^5 = 0.59, (0.75)^3 = 0.42, and pass^k never exceeding pass@k
- `tests/test_policy_and_grade.py`: every task label follows the written policy, grading rejects duplicate refunds, wrong cancellations and missing or extra messages, and the tools themselves do not enforce the policy
- `tests/test_pipeline.py`: a perfect fake agent passes everything; a fake that sometimes skips the final message shows pass^8 well below pass@1

## Limitation

30 single-turn tasks and 8 runs per task is a small sample: each task's pass rate is measured in steps of 1/8, so treat the numbers as an illustration of the gap, not a benchmark of the model. Real customer conversations are multi-turn, which tau-bench shows is harder.

## Sources

- Anthropic, "Demystifying evals for AI agents", 9 January 2026
- Yao et al., "tau-bench", arXiv 2406.12045, June 2024 (introduced pass^k)
