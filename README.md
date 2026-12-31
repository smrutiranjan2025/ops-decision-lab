# Operations Decision Lab

**Where does a slow process lose time, and which fix is worth paying for?**

Two common operations problems, each worked through to a recommendation:

- **Vendor onboarding:** three fixes are proposed. Which one shortens the wait most?
- **Service staffing:** how few people can run a counter and still meet a waiting-time target?

## The answers

**1. Run the vendor reviews in parallel.** That one change cuts the average wait from **33.4 to 22.3
days**. A document checklist saves 1.2 days, and a fast track for low-risk vendors saves 4.0.

![Onboarding time under five designs](docs/images/onboarding.png)

**2. Do not plan with averages.** A spreadsheet of average step times promises that parallel reviews
save 14.0 days. The simulation finds **11.1**. When four reviews run together, the vendor waits for
the slowest, and one of the four is usually late.

| Design | Average days | 90% finish within | Finished in 30 days | Break-even budget per year |
|---|---|---|---|---|
| Today | 33.4 | 43.5 days | 35% | |
| Document checklist | 32.2 | 41.8 days | 41% | 14,600 |
| Fast track (40% of vendors) | 29.4 | 40.9 days | 55% | 48,000 |
| **Parallel reviews** | **22.3** | **30.1 days** | **90%** | **133,000** |
| All three | 20.3 | 27.5 days | 95% | 156,800 |

The break-even budget is the most a fix can cost before it stops paying for itself, assuming 120
vendors a year and a delay cost of 100 per vendor per day.

**3. Three staff, not two.** With an arrival every 3 minutes and 4 minutes to serve, averages say two
people are enough. In 500 simulated days, 22% of customers then waited more than 5 minutes. With
three staff it was 2%, inside the 10% target.

Read the [one-page decision memo](docs/decision-memo.md).

![Decision app](docs/images/app.png)

## Run it

Needs Python 3.11 or newer.

```bash
git clone https://github.com/smrutiranjan2025/ops-decision-lab.git
cd ops-decision-lab
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/run_results.py   # every number and chart above
streamlit run app.py            # try your own assumptions
pytest
```

## How it works

| File | What it does |
|---|---|
| [`onboarding.py`](src/ops_lab/onboarding.py) | Works out lead time twice: from averages, and by simulating 100,000 vendors with uneven step times |
| [`staffing.py`](src/ops_lab/staffing.py) | Simulates full days at a counter with SimPy and adds staff until the target is met |

**Why trust it?** With randomness switched off, the onboarding simulation matches the hand
calculation. Over very long days, the counter simulation matches the standard queueing formula
(Erlang C). Both checks run automatically in [`tests/`](tests/).

## Limits

- **All inputs are illustrative.** They are not measurements from any company. Replace them with
  your own before deciding anything.
- Reviewers are assumed to have capacity. If one person does several reviews, running them in
  parallel will save less.
- Step times are assumed to be independent and to vary by 60% around their average. The app lets you
  change this.
- Customers never give up and leave the line.

## Next

Limit reviewer capacity, then fit the step times to a real process log.

## Background

This grew out of coursework in the executive MBA programme at IIM Mumbai. The models were extended
and rewritten for this repository. Code: [MIT](LICENSE).
