"""Regenerate every number and chart quoted in the README and decision memo."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ops_lab.onboarding import SCENARIOS, break_even_budget, summarise
from ops_lab.staffing import cheapest_staffing, erlang_c_wait

ROOT = Path(__file__).resolve().parents[1]
VENDORS_PER_YEAR, COST_PER_DAY = 120, 100  # illustrative

onboarding = {name: summarise(d, vendors=100_000) for name, d in SCENARIOS.items()}
today = onboarding["Today"]["simulated_mean_days"]
for row in onboarding.values():
    row["days_saved"] = today - row["simulated_mean_days"]
    row["break_even_budget"] = break_even_budget(row["days_saved"], VENDORS_PER_YEAR, COST_PER_DAY)
variability = {str(v): summarise(SCENARIOS["Parallel reviews"], vendors=100_000, variability=v)
               for v in (0, 0.3, 0.6, 1.0)}
staff, tried = cheapest_staffing(days=500)
for row in tried:
    formula = erlang_c_wait(row["staff"])
    row["formula_wait"] = formula if formula != float("inf") else None

results = {"onboarding": onboarding, "parallel_by_variability": variability,
           "recommended_staff": staff, "staffing": tried}
(ROOT / "results/results.json").write_text(json.dumps(results, indent=2) + "\n")

fig, ax = plt.subplots(figsize=(9, 4.2))
names = list(onboarding)[::-1]
mean = [onboarding[n]["simulated_mean_days"] for n in names]
p90 = [onboarding[n]["p90_days"] for n in names]
ax.hlines(names, mean, p90, color="#9db4c8", linewidth=6)
ax.scatter(mean, names, color="#0b4f7d", s=80, zorder=3, label="Average vendor")
ax.scatter(p90, names, color="#c8553d", s=80, zorder=3, label="Slowest 1 in 10 take longer than this")
for name, m, p in zip(names, mean, p90):
    ax.annotate(f"{m:.1f}", (m, name), xytext=(-9, 0), textcoords="offset points", ha="right", va="center")
    ax.annotate(f"{p:.1f}", (p, name), xytext=(9, 0), textcoords="offset points", va="center")
ax.set(xlim=(0, max(p90) + 7), xlabel="Calendar days to onboard a vendor",
       title="Running reviews in parallel is the fix that matters")
ax.spines[["top", "right"]].set_visible(False)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False)
fig.tight_layout()
fig.savefig(ROOT / "docs/images/onboarding.png", dpi=150)
print(json.dumps(results, indent=2))
