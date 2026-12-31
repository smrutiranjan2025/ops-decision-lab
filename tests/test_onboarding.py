import numpy as np
import pytest

from ops_lab.onboarding import (SCENARIOS, Design, average_based_days, break_even_budget,
                                simulate_days)


@pytest.mark.parametrize("name,days", [("Today", 33.4), ("Document checklist", 32.2),
                                       ("Parallel reviews", 19.4), ("Fast track (40%)", 29.4)])
def test_average_model_matches_hand_calculation(name, days):
    assert average_based_days(SCENARIOS[name]) == pytest.approx(days)


@pytest.mark.parametrize("design", SCENARIOS.values(), ids=SCENARIOS.keys())
def test_simulation_agrees_with_averages_when_timing_is_fixed(design):
    days = simulate_days(design, vendors=100_000, variability=0)
    assert days.mean() == pytest.approx(average_based_days(design), abs=0.1)


def test_random_timing_leaves_sequential_mean_unchanged():
    days = simulate_days(SCENARIOS["Today"], vendors=100_000)
    assert days.mean() == pytest.approx(33.4, abs=0.2)


def test_averages_overstate_the_benefit_of_parallel_work():
    design = SCENARIOS["Parallel reviews"]
    assert simulate_days(design).mean() > average_based_days(design) + 1


def test_same_seed_repeats_and_parallel_is_never_slower():
    today = simulate_days(Design(), vendors=1000)
    assert np.array_equal(today, simulate_days(Design(), vendors=1000))
    assert (simulate_days(Design(parallel_reviews=True), vendors=1000) <= today).all()


def test_break_even_and_input_checks():
    assert break_even_budget(10, 100, 50) == 50_000
    with pytest.raises(ValueError):
        Design(rework_probability=1.2)
