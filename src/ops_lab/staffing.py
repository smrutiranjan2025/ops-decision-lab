"""Service counter staffing: the fewest staff that still meet a waiting-time target.

Customers arrive at random and join one shared line. The counter opens empty and
stops admitting customers at closing time, but serves everyone already in line.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

import numpy as np
import simpy


@dataclass(frozen=True)
class Demand:
    open_minutes: float = 480
    mean_interarrival: float = 3.0
    mean_service: float = 4.0

    def __post_init__(self):
        if min(self.open_minutes, self.mean_interarrival, self.mean_service) <= 0:
            raise ValueError("all demand values must be positive")


def run_day(staff: int, seed: int, demand: Demand = Demand()) -> np.ndarray:
    """Simulate one day and return each customer's wait in minutes."""
    if staff < 1:
        raise ValueError("need at least one member of staff")
    # Separate streams: every staffing level faces the same customers.
    arrivals_rng, service_rng = random.Random(f"arrivals-{seed}"), random.Random(f"service-{seed}")
    env = simpy.Environment()
    counter = simpy.Resource(env, capacity=staff)
    waits: list[float] = []

    def customer(service_time):
        arrived = env.now
        with counter.request() as turn:
            yield turn
            waits.append(env.now - arrived)
            yield env.timeout(service_time)

    def arrivals():
        while True:
            yield env.timeout(arrivals_rng.expovariate(1 / demand.mean_interarrival))
            if env.now >= demand.open_minutes:
                return
            env.process(customer(service_rng.expovariate(1 / demand.mean_service)))

    env.process(arrivals())
    env.run()
    return np.array(waits)


def erlang_c_wait(staff: int, demand: Demand = Demand()) -> float:
    """Long-run average wait from the M/M/c formula, used to check the simulation."""
    load = demand.mean_service / demand.mean_interarrival
    if load >= staff:
        return math.inf
    queued = load**staff / (math.factorial(staff) * (1 - load / staff))
    p_wait = queued / (sum(load**k / math.factorial(k) for k in range(staff)) + queued)
    return p_wait / (staff / demand.mean_service - 1 / demand.mean_interarrival)


def evaluate(staff: int, days: int = 200, max_wait: float = 5.0, demand: Demand = Demand()) -> dict:
    """Average wait and the share of customers waiting longer than ``max_wait``."""
    if days < 2:
        raise ValueError("need at least two simulated days")
    runs = [run_day(staff, seed, demand) for seed in range(days)]
    daily_mean = np.array([r.mean() if r.size else 0.0 for r in runs])
    late = np.array([(r > max_wait).sum() for r in runs])
    served = np.array([r.size for r in runs])
    late_share = late.sum() / served.sum()
    # Uncertainty is measured across days, since waits within a day are related.
    late_se = np.std(late - late_share * served, ddof=1) / (math.sqrt(days) * served.mean())
    return {
        "staff": staff,
        "mean_wait": float(daily_mean.mean()),
        "mean_wait_margin": float(1.96 * daily_mean.std(ddof=1) / math.sqrt(days)),
        "late_pct": float(100 * late_share),
        "late_pct_upper": float(100 * (late_share + 1.96 * late_se)),
    }


def cheapest_staffing(late_limit_pct: float = 10.0, max_staff: int = 12, **kwargs) -> tuple[int | None, list[dict]]:
    """Add staff until the target is met with statistical confidence."""
    tried = []
    for staff in range(1, max_staff + 1):
        tried.append(evaluate(staff, **kwargs))
        if tried[-1]["late_pct_upper"] <= late_limit_pct:
            return staff, tried
    return None, tried
