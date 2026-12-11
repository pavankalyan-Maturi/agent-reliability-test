from reliability.metrics import averaged, independent_runs, pass_at_k, pass_hat_k


def test_video_headline_numbers():
    assert round(independent_runs(0.9, 5), 2) == 0.59
    assert round(independent_runs(0.75, 3), 2) == 0.42


def test_always_and_never():
    assert pass_hat_k(8, 8, 8) == 1.0
    assert pass_at_k(8, 0, 8) == 0.0
    assert pass_hat_k(8, 0, 1) == 0.0


def test_k1_is_plain_success_rate():
    assert pass_at_k(8, 6, 1) == 6 / 8
    assert pass_hat_k(8, 6, 1) == 6 / 8


def test_flaky_task():
    # 6 of 8 runs passed: all 8 passing is impossible, at least one of 8 is certain
    assert pass_hat_k(8, 6, 8) == 0.0
    assert pass_at_k(8, 6, 8) == 1.0
    # all 3 of 3 passing: C(6,3)/C(8,3) = 20/56
    assert abs(pass_hat_k(8, 6, 3) - 20 / 56) < 1e-12


def test_pass_hat_never_above_pass_at():
    for c in range(9):
        for k in range(1, 9):
            assert pass_hat_k(8, c, k) <= pass_at_k(8, c, k) + 1e-12


def test_average_over_tasks():
    # one task always passes, one passes half the time
    per_task = [(8, 8), (8, 4)]
    assert averaged(per_task, 1, pass_hat_k) == 0.75
