import math

import pytest

from ops_lab.staffing import Demand, cheapest_staffing, erlang_c_wait, evaluate, run_day


def test_erlang_c_known_value():
    # Load 4/3 on 2 servers: P(wait) = 8/15, so the wait is (8/15) / (1/2 - 1/3) = 3.2.
    assert erlang_c_wait(2) == pytest.approx(3.2)
    assert erlang_c_wait(1) == math.inf


def test_long_day_approaches_the_formula():
    long_day = Demand(open_minutes=20_000)
    assert evaluate(2, days=20, demand=long_day)["mean_wait"] == pytest.approx(3.2, rel=0.08)


def test_opening_empty_makes_a_normal_day_shorter_than_the_formula():
    # The gap is about 0.25 minutes, so it takes many days to separate from noise.
    result = evaluate(2, days=1500)
    assert result["mean_wait"] + result["mean_wait_margin"] < 3.2


def test_plenty_of_staff_means_no_waiting():
    assert run_day(50, seed=1).max() == 0


def test_recommendation_is_the_first_level_that_passes():
    staff, tried = cheapest_staffing(days=60)
    assert tried[-1]["staff"] == staff
    assert all(row["late_pct_upper"] > 10 for row in tried[:-1])


def test_impossible_target_returns_none():
    assert cheapest_staffing(max_staff=1, days=5)[0] is None
