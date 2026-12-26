"""Robustness and scenario checks for the lead-selection knapsack.

Run after model.py. Fixed seed so every number in the paper is reproducible.
"""
import json, random
from model import load, knapsack_optimal, expected_value, HOURS_PER_WEEK

SEED = 20261227


def monte_carlo(leads, budget, trials=2000, spread=0.30, seed=SEED):
    """Perturb every close probability by +/-spread (uniform) and see how often
    the recommended set, and each lead in it, survives."""
    rng = random.Random(seed)
    base_ids, base_val = knapsack_optimal(leads, budget)
    same_set = 0
    keep = {l["id"]: 0 for l in leads}
    values = []
    for _ in range(trials):
        perturbed = [dict(l, p=min(1.0, max(0.0, l["p"] * (1 + rng.uniform(-spread, spread)))))
                     for l in leads]
        ids, val = knapsack_optimal(perturbed, budget)
        values.append(val)
        if ids == base_ids:
            same_set += 1
        for i in ids:
            keep[i] += 1
    values.sort()
    return {
        "trials": trials, "probability_spread": spread, "seed": seed,
        "base_expected_revenue_inr": round(base_val, 2),
        "share_identical_recommendation": round(same_set / trials, 4),
        "mean_expected_revenue_inr": round(sum(values) / trials, 2),
        "p05_inr": round(values[int(0.05 * trials)], 2),
        "p95_inr": round(values[int(0.95 * trials)], 2),
        "lead_retention": {k: round(v / trials, 3) for k, v in sorted(keep.items())},
    }


def scenario_quote_error(leads, budget, factors=(-0.20, -0.10, 0.0, 0.10, 0.20)):
    """If every quote is off by the same percentage, does the plan change?"""
    out = []
    for f in factors:
        scaled = [dict(l, value=l["value"] * (1 + f)) for l in leads]
        ids, val = knapsack_optimal(scaled, budget)
        out.append({"quote_error_pct": round(f * 100), "leads": sorted(ids),
                    "expected_revenue_inr": round(val, 2)})
    return out


def switching_point(leads, budget):
    """Smallest extra budget at which each currently-rejected lead enters the plan."""
    base_ids, _ = knapsack_optimal(leads, budget)
    out = []
    for l in leads:
        if l["id"] in base_ids:
            continue
        entered_at = None
        step = 0.5
        extra = step
        while extra <= 30:
            ids, _ = knapsack_optimal(leads, budget + extra)
            if l["id"] in ids:
                entered_at = extra
                break
            extra += step
        out.append({"lead": l["id"], "quote_inr": l["value"],
                    "enters_plan_at_extra_hours": entered_at})
    return out


if __name__ == "__main__":
    leads = load("leads.csv")
    res = {
        "monte_carlo": monte_carlo(leads, HOURS_PER_WEEK),
        "quote_error_scenarios": scenario_quote_error(leads, HOURS_PER_WEEK),
        "switching_points": switching_point(leads, HOURS_PER_WEEK),
    }
    with open("out/robustness.json", "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2)
    mc = res["monte_carlo"]
    print("Monte Carlo (%d trials, +/-%d%% on every close probability, seed %d)"
          % (mc["trials"], mc["probability_spread"] * 100, mc["seed"]))
    print("  base expected revenue: INR %.0f" % mc["base_expected_revenue_inr"])
    print("  share of runs with the identical lead set: %.1f%%" % (100 * mc["share_identical_recommendation"]))
    print("  expected revenue 5th-95th pct: INR %.0f - %.0f" % (mc["p05_inr"], mc["p95_inr"]))
    print("  per-lead retention:", json.dumps(mc["lead_retention"]))
    print("\nQuote-error scenarios:")
    for row in res["quote_error_scenarios"]:
        print("  %+d%% -> INR %.0f  %s" % (row["quote_error_pct"], row["expected_revenue_inr"],
                                          ",".join(row["leads"])))
    print("\nSwitching points (extra selling hours needed to make a rejected lead worth chasing):")
    for row in res["switching_points"]:
        print("  %s (INR %.0f): %s h" % (row["lead"], row["quote_inr"],
                                         row["enters_plan_at_extra_hours"]))
