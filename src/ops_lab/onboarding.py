"""Vendor onboarding lead time: a formula for averages and a simulation for ranges.

All step times are illustrative estimates, in calendar days of waiting. They are
not measurements from any company.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# Waiting days before each step that is never skipped or run in parallel.
INTAKE_WAITS = {"Vendor list check": 1, "Questionnaire sent": 1,
                "Vendor returns documents": 5, "Completeness check": 1}
REVIEW_WAITS = {"Quality audit": 5, "Finance check": 4, "Legal review": 5, "IT security review": 5}
FAST_TRACK_SKIPS = ("Quality audit", "IT security review")
APPROVAL_WAIT = 2
SETUP_WAITS = {"ERP record created": 1, "Vendor activated": 1}
REWORK_WAITS = {"Vendor resubmits": 5, "Documents rechecked": 1}


@dataclass(frozen=True)
class Design:
    """One way of running the process."""
    rework_probability: float = 0.40
    parallel_reviews: bool = False
    fast_track_share: float = 0.0

    def __post_init__(self):
        for name in ("rework_probability", "fast_track_share"):
            if not 0 <= getattr(self, name) <= 1:
                raise ValueError(f"{name} must be between 0 and 1")


SCENARIOS = {
    "Today": Design(),
    "Document checklist": Design(rework_probability=0.20),
    "Parallel reviews": Design(parallel_reviews=True),
    "Fast track (40%)": Design(fast_track_share=0.40),
    "All three": Design(0.20, True, 0.40),
}


def average_based_days(design: Design) -> float:
    """Lead time if every step always took exactly its average time."""
    combine = max if design.parallel_reviews else sum
    full = combine(REVIEW_WAITS.values())
    fast = combine(v for k, v in REVIEW_WAITS.items() if k not in FAST_TRACK_SKIPS)
    reviews = (1 - design.fast_track_share) * full + design.fast_track_share * fast
    return (sum(INTAKE_WAITS.values()) + reviews + APPROVAL_WAIT + sum(SETUP_WAITS.values())
            + design.rework_probability * sum(REWORK_WAITS.values()))


def simulate_days(design: Design, vendors: int = 20_000, variability: float = 0.6,
                  seed: int = 1) -> np.ndarray:
    """Simulated lead time for each vendor.

    Each wait is gamma distributed around its average. ``variability`` is the
    standard deviation divided by the average; 0 switches timing randomness off.
    The same seed gives every design the same underlying vendors.
    """
    if vendors < 1 or variability < 0:
        raise ValueError("vendors must be positive and variability cannot be negative")
    rng = np.random.default_rng(seed)

    def waits(averages) -> np.ndarray:
        averages = np.asarray(list(averages), dtype=float)
        if variability == 0:
            return np.tile(averages, (vendors, 1))
        shape = 1 / variability**2
        return rng.gamma(shape, averages / shape, size=(vendors, len(averages)))

    # Draw everything in a fixed order so designs are compared on the same vendors.
    fixed = waits([*INTAKE_WAITS.values(), APPROVAL_WAIT, *SETUP_WAITS.values()]).sum(axis=1)
    reviews = waits(REVIEW_WAITS.values())
    rework = waits(REWORK_WAITS.values()).sum(axis=1)
    needs_rework = rng.random(vendors) < design.rework_probability
    fast_track = rng.random(vendors) < design.fast_track_share

    skipped = np.array([name in FAST_TRACK_SKIPS for name in REVIEW_WAITS])
    reviews = np.where(fast_track[:, None] & skipped, 0.0, reviews)
    review_days = reviews.max(axis=1) if design.parallel_reviews else reviews.sum(axis=1)
    return fixed + review_days + needs_rework * rework


def summarise(design: Design, target_days: float = 30, **kwargs) -> dict:
    days = simulate_days(design, **kwargs)
    return {
        "average_based_days": average_based_days(design),
        "simulated_mean_days": float(days.mean()),
        "p90_days": float(np.quantile(days, 0.9)),
        "on_time_pct": float(100 * (days <= target_days).mean()),
    }


def break_even_budget(days_saved: float, vendors_per_year: float, cost_per_day: float) -> float:
    """Most a fix can cost per year before it stops paying for itself."""
    return days_saved * vendors_per_year * cost_per_day
