"""pass@k and pass^k from repeated runs, with the standard unbiased estimators.

For one task run n times with c successes:
  pass@k = 1 - C(n-c, k) / C(n, k)   chance that at least one of k runs succeeds
  pass^k = C(c, k) / C(n, k)         chance that all k runs succeed
Both are averaged over tasks. pass@1 equals pass^1 (the plain success rate).
"""
from math import comb


def pass_at_k(n: int, c: int, k: int) -> float:
    if k > n:
        raise ValueError("k cannot exceed the number of runs")
    if n - c < k:
        return 1.0
    return 1.0 - comb(n - c, k) / comb(n, k)


def pass_hat_k(n: int, c: int, k: int) -> float:
    if k > n:
        raise ValueError("k cannot exceed the number of runs")
    return comb(c, k) / comb(n, k)


def averaged(per_task: list[tuple[int, int]], k: int, fn) -> float:
    """Mean of fn(n, c, k) over tasks; per_task is a list of (n, c)."""
    return sum(fn(n, c, k) for n, c in per_task) / len(per_task)


def independent_runs(p: float, k: int) -> float:
    """The textbook shortcut: if every run succeeds with chance p, independently."""
    return p ** k
