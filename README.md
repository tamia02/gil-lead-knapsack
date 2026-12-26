# Which leads should a one-person studio chase this week?

A 0/1 knapsack model for allocating a fixed number of selling hours across an open pipeline.

Entry for the **Global Mathematical Modeling & Innovation Challenge** (Global Innovation League,
December 2026), track: **Optimization & Decision Science**.

**The decision:** which leads to work this week, given more open quotes than hours.
**The result that matters:** at 10 selling hours and the 14-lead sample pipeline, the plan is 8 leads
for **INR 64,150 expected revenue**, versus INR 62,775 for the "best value per hour first" habit
(+2.2%) and INR 33,500 for "chase the biggest quotes" (-47.8%). The exact list changes in 81.5% of
2,000 probability-perturbation runs, but expected revenue stays within about ±9%, so the
recommendation is a stable five-lead **core** plus interchangeable marginal slots, not a fixed list.

Read `paper.pdf` for the full write-up (variables and units, equations, validation, sensitivity,
limitations, AI-assistance disclosure).

## Files

| File | What it is |
| --- | --- |
| `model.py` | The model: exact 0/1 knapsack by dynamic programming over half-hour slots, two greedy baselines, a fractional upper bound, an exhaustive optimality check, and sensitivity sweeps |
| `robustness.py` | Monte Carlo over close probabilities (±30%, 2,000 trials, seed 20261227), quote-error scenarios, and per-lead switching points |
| `leads.csv` | **Synthetic** sample pipeline: 14 leads with `quote_inr`, `close_probability`, `chase_hours` |
| `out/results.json` | Output of `model.py` |
| `out/robustness.json` | Output of `robustness.py` |
| `paper.pdf` | The write-up |
| `paper.html` | Source of the write-up |

## Reproduce

Python 3.9+ (developed on 3.11). Standard library only: no packages, no network, no API keys.

```bash
python3 model.py leads.csv     # writes out/results.json
python3 robustness.py          # writes out/robustness.json
```

Expected check: for H = 10 hours the optimal set is `L01 L02 L05 L06 L09 L11 L12 L13`, expected
revenue 64,150.00 INR, 10.0 hours used. The Monte Carlo is seeded (`random.Random(20261227)`) so its
numbers are identical on every run.

## Using your own pipeline

Replace `leads.csv` with your own rows, same four columns:

- `id` — any label
- `quote_inr` — the amount you collect if the lead closes, in INR
- `close_probability` — your estimate it closes if worked this week, 0 to 1
- `chase_hours` — selling hours needed to bring it to a decision, in hours (multiples of 0.5)

Then set `HOURS_PER_WEEK` at the top of `model.py`.

## Data and credit

All numbers in `leads.csv` are synthetic and illustrative. No client data, no scraped data, nothing
private. The knapsack formulation and the fractional relaxation are standard textbook results
(Kellerer, Pferschy & Pisinger, *Knapsack Problems*, 2004); all code here was written for this entry
and reuses nothing from other projects. AI assistance is disclosed in §8 of `paper.pdf`.
