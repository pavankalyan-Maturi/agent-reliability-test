# Agent reliability test: pass once vs pass every time

A small customer-support agent handles 30 refund and cancellation requests. Every request is run several times, and every run is graded by the final state of a fake order database (which items were refunded, for how much, which orders were cancelled, and whether the customer got exactly one message), not by what the agent says it did.

The summary reports:

- **pass@1**: the chance that one run succeeds
- **pass@k**: at least one of k runs succeeds
- **pass^k** ("pass hat k"): all k runs succeed, which is what customers feel, because each customer gets a single run
- the **flaky middle**: tasks that pass in some runs and fail in others

The recording: [docs/demo-recording.mp4](https://github.com/pavankalyan-Maturi/agent-reliability-test/raw/main/docs/demo-recording.mp4) (56 seconds, one continuous take recorded in GitHub Actions with vhs).

This repository supports a video proposal for the Jam with AI channel: "AI Agent Reliability: 5 Concepts Explained in 11 Minutes".

## Results (11 December 2026)

Measured with the Anthropic API from GitHub Actions. Raw runs are in `results/*.jsonl` and the run log in `results/experiment_log.txt`.

| Suite | Model | Runs per task | pass@1 | pass@4 | pass^4 | pass^8 |
| --- | --- | --- | --- | --- | --- | --- |
| Realistic | Claude Haiku 4.5 | 4 | 70.0% | 90.0% | 43.3% | not measured |
| Realistic | Claude Haiku 5.5 | 8 | 100% | 100% | 100% | 100% |
| Simple | Claude Haiku 5.5 | 8 | 100% | 100% | 100% | 100% |

- **Haiku 4.5:** 13 tasks always passed, 3 never passed and 14 were in the flaky middle. Of the 36 failed runs, 18 got the refunds wrong (for example, refunding a vacuum delivered 91 days ago when the faulty-item window is 90 days, or missing a refund that was due) and 18 ended without sending the customer a message.
- **The shortcut vs the measurement:** if every task passed 70% of the time independently, pass^4 would be 0.70^4 = 24%. The measured pass^4 is 43%, because failures cluster in some tasks. It is still far below pass@1: the gap measures flakiness.
- **Haiku 5.5:** all 480 runs passed (240 realistic, 240 simple). With 0 failures in 240 realistic runs, the per-run failure rate on these tasks is very likely below 1.25% (the "rule of three": 3/240).
- The Haiku 4.5 experiment stopped during its fifth round when the API credit ran out, so it has 4 complete runs per task. The 14 runs of the unfinished round are saved but left out of the metrics, so every task has the same number of runs.

## The agent

- **Tools:** `list_orders`, `get_order`, `issue_refund(order_id, sku, amount)`, `cancel_order`, `send_message`. The tools do not enforce the policy; the agent has to follow it.
- **Realistic policy (system prompt in `reliability/realistic.py`):** only delivered orders can be refunded; processing orders are cancelled; shipped orders wait. Change of mind within 30 days, 100% if unopened and 85% if opened. Damaged, defective or wrong items within 90 days at 100%. Final-sale items only for faults. Shipping is refunded once per order, and only with a faulty-item refund. Nothing already refunded, nothing for other customers, nothing not asked for, and exactly one message at the end.
- **Data:** 18 orders and 30 tasks in `data/realistic/`, with edge cases such as day 30 vs 31, day 90 vs 91, an item already refunded, a final-sale item, "I ordered the wrong model" (a change of mind, not a wrong item), a customer asking for shipping on a change of mind, and an order that belongs to someone else.
- **Simple suite:** one item per order and a ready-made day count (`data/orders.json`, `data/tasks.json`). Haiku 5.5 passed all of it, which is why the realistic suite exists.
- **Grading:** the expected end state of every task is computed from the written policy in plain code (`expected()` in `reliability/realistic.py`), and the key labels are also checked by hand in `tests/test_realistic.py`.

## Setup

Requires Python 3.10+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/pavankalyan-Maturi/agent-reliability-test
cd agent-reliability-test
uv sync
uv run pytest            # 23 offline tests, no API key needed
```

Read the saved results (no key, no cost):

```bash
uv run python -m reliability.summary                       # every results/*.jsonl
uv run python -m reliability.show results/realistic-claude-haiku-4-5.jsonl R16   # one failed run, step by step
```

Run it yourself (30 tasks x 8 runs on Haiku 5.5 cost about $0.25):

```bash
export ANTHROPIC_API_KEY=...            # PowerShell: $env:ANTHROPIC_API_KEY="..."
uv run python -m reliability.run --suite realistic --model claude-haiku-5-5 --runs 8
uv run python -m reliability.summary
```

Offline dry run with a scripted fake agent that slips 15% of the time:

```bash
uv run python -m reliability.run --provider fake --slip 0.15 --runs 8 --out results/fake.jsonl
uv run python -m reliability.summary results/fake.jsonl
```

In GitHub Actions, a commit message containing `[run-experiment]` runs `experiment.json` with the `ANTHROPIC_API_KEY` repository secret and commits the results back; `[record-demo]` records `docs/demo-recording.mp4` from `docs/demo.tape`.

## Expected output

`uv run python -m reliability.summary results/realistic-claude-haiku-4-5.jsonl` prints (first lines; the per-task list follows):

```
realistic suite, claude-haiku-4-5: 30 tasks x 4 runs = 120 runs
(14 extra runs from an unfinished round are left out, so every task has 4 runs)

  k   pass@k   pass^k     p1^k  pass^k
  1    70.0%    70.0%    70.0%  ############################
  2    83.9%    56.1%    49.0%  ######################
  3    89.2%    47.5%    34.3%  ###################
  4    90.0%    43.3%    24.0%  #################

pass@k: at least one of k runs passed.  pass^k: all k runs passed.
p1^k: what pass^k would be if every task had the same pass rate (the 0.9^5 shortcut).

Always passed: 13 tasks.  Never passed: 3 ['R08', 'R16', 'R25'].
Flaky middle (passed some runs, failed others): 14 tasks
```

## How the metrics are computed

For a task with n runs and c successes (standard unbiased estimators, averaged over tasks):

- pass@k = 1 - C(n-c, k) / C(n, k)
- pass^k = C(c, k) / C(n, k)

`p1^k` is the shortcut that assumes every task has the same success rate and runs are independent (for example 0.9^5 = 59%).

## What was tested

- `tests/test_metrics.py`: the estimators, 0.9^5 = 0.59, (0.75)^3 = 0.42, and pass^k never exceeding pass@k
- `tests/test_realistic.py`: hand-checked labels for the edge cases, day counts, amount and shipping grading, that the tools do not enforce the policy, and that a perfect fake agent passes every task
- `tests/test_policy_and_grade.py` and `tests/test_pipeline.py`: the same checks for the simple suite, and that a fake agent with a 20% slip rate shows pass^8 far below pass@1

## Reused vs new

All of the code was written for this project. It uses only the Anthropic Python SDK and the Python standard library (pytest for tests). The pass@k formula is the standard unbiased estimator from the Codex paper (Chen et al., 2021), and pass^k follows tau-bench.

## Limitation

These are 30 single-turn tasks with a policy written to be unambiguous, 4 to 8 runs each. That is enough to show the gap between pass@1 and pass^k, not to benchmark a model. Real customer conversations are multi-turn, which tau-bench shows is harder, so a model that scores 100% here can still fail in production.

## Sources

- Anthropic, "Demystifying evals for AI agents", 9 January 2026
- Yao et al., "tau-bench", arXiv 2406.12045, June 2024 (introduced pass^k)
