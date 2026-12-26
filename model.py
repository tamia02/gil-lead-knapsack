"""Which leads should a one-person studio chase this week?

Optimization & Decision Science track, Global Mathematical Modeling & Innovation Challenge
(Global Innovation League, December 2026).

Objective: maximise expected collected revenue from a fixed pool of selling hours.
Method: 0/1 knapsack over half-hour slots, compared with two greedy baselines, a
fractional-knapsack upper bound, and exhaustive search on a small instance.

All inputs in leads.csv are SYNTHETIC illustrative numbers, not real client data.
"""
import csv
import itertools
import json
import math
import sys

SLOT_HOURS = 0.5          # one knapsack item slot = 30 minutes
HOURS_PER_WEEK = 10.0     # selling hours available in the week


def load(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.append({
                "id": r["id"],
                "value": float(r["quote_inr"]),
                "p": float(r["close_probability"]),
                "hours": float(r["chase_hours"]),
            })
    return rows


def expected_value(leads, chosen):
    return sum(l["value"] * l["p"] for l in chosen)


def hours_used(chosen):
    return sum(l["hours"] for l in chosen)


def feasible(chosen, budget):
    return hours_used(chosen) <= budget + 1e-9


def knapsack_optimal(leads, budget, slot=SLOT_HOURS):
    """Exact 0/1 knapsack. Values are scaled to integers (paise-free rupees) for the DP."""
    cap = int(round(budget / slot))
    n = len(leads)
    items = [(int(round(l["hours"] / slot)), l["value"] * l["p"], l["id"]) for l in leads]
    if any(w > cap for w, _, _ in items):
        items = [(min(w, cap), v, i) for w, v, i in items]
    # DP over items and capacity
    dp = [[0.0] * (cap + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        w, v, _ = items[i - 1]
        for c in range(cap + 1):
            best = dp[i - 1][c]
            if w <= c:
                best = max(best, dp[i - 1][c - w] + v)
            dp[i][c] = best
    # reconstruct
    chosen, c = [], cap
    for i in range(n, 0, -1):
        w, v, lid = items[i - 1]
        if c >= w and abs(dp[i][c] - (dp[i - 1][c - w] + v)) < 1e-9:
            chosen.append(lid)
            c -= w
    return set(chosen), dp[n][cap]


def greedy_density(leads, budget):
    """Baseline 1: pick by expected value per hour (classic greedy)."""
    order = sorted(leads, key=lambda l: -(l["value"] * l["p"]) / l["hours"])
    chosen, used = [], 0.0
    for l in order:
        if used + l["hours"] <= budget + 1e-9:
            chosen.append(l)
            used += l["hours"]
    return chosen


def greedy_value(leads, budget):
    """Baseline 2: pick by quoted value only, ignoring probability and effort."""
    order = sorted(leads, key=lambda l: -l["value"])
    chosen, used = [], 0.0
    for l in order:
        if used + l["hours"] <= budget + 1e-9:
            chosen.append(l)
            used += l["hours"]
    return chosen


def fractional_upper_bound(leads, budget):
    """Upper bound: fractional knapsack (relaxing the 0/1 constraint)."""
    order = sorted(leads, key=lambda l: -(l["value"] * l["p"]) / l["hours"])
    remaining, total = budget, 0.0
    for l in order:
        if remaining <= 0:
            break
        take = min(l["hours"], remaining)
        total += take * (l["value"] * l["p"]) / l["hours"]
        remaining -= take
    return total


def exhaustive_best(leads, budget):
    """Ground truth by enumeration, only for small n."""
    best_val, best_set = -1.0, None
    for r in range(len(leads) + 1):
        for combo in itertools.combinations(leads, r):
            if feasible(combo, budget):
                v = expected_value(leads, combo)
                if v > best_val:
                    best_val, best_set = v, combo
    return {l["id"] for l in best_set}, best_val


def run(leads_path, budget=HOURS_PER_WEEK, out_prefix="out/results"):
    leads = load(leads_path)
    by_id = {l["id"]: l for l in leads}

    opt_ids, opt_val = knapsack_optimal(leads, budget)
    dens = greedy_density(leads, budget)
    val_only = greedy_value(leads, budget)
    ub = fractional_upper_bound(leads, budget)

    result = {
        "hours_available": budget,
        "slot_hours": SLOT_HOURS,
        "leads_considered": len(leads),
        "optimal": {"leads": sorted(opt_ids), "expected_revenue_inr": round(opt_val, 2),
                    "hours_used": round(sum(by_id[i]["hours"] for i in opt_ids), 2)},
        "baseline_density": {"leads": sorted(l["id"] for l in dens),
                             "expected_revenue_inr": round(expected_value(leads, dens), 2),
                             "hours_used": round(hours_used(dens), 2)},
        "baseline_value_only": {"leads": sorted(l["id"] for l in val_only),
                                "expected_revenue_inr": round(expected_value(leads, val_only), 2),
                                "hours_used": round(hours_used(val_only), 2)},
        "fractional_upper_bound_inr": round(ub, 2),
        "gap_to_upper_bound_pct": round(100 * (ub - opt_val) / ub, 2) if ub else None,
    }

    # Optimality check by exhaustive search on a reduced instance (first 12 leads, 6 hours)
    small = leads[:12]
    if len(small) <= 16:
        ex_ids, ex_val = exhaustive_best(small, 6.0)
        kn_ids, kn_val = knapsack_optimal(small, 6.0)
        result["optimality_check"] = {
            "instance": "first %d leads, 6.0 hours" % len(small),
            "exhaustive_best_inr": round(ex_val, 2),
            "knapsack_inr": round(kn_val, 2),
            "sets_identical": ex_ids == kn_ids,
        }

    # Sensitivity: sweep the hours budget
    sweep = []
    for h in [4, 6, 8, 10, 12, 14, 16, 20]:
        ids, v = knapsack_optimal(leads, float(h))
        sweep.append({"hours": h, "expected_revenue_inr": round(v, 2),
                      "leads": sorted(ids)})
    result["sensitivity_hours"] = sweep

    # Sensitivity: scale every probability by a factor
    prob_sweep = []
    for factor in [0.6, 0.8, 1.0, 1.2, 1.4]:
        scaled = [dict(l, p=min(1.0, l["p"] * factor)) for l in leads]
        ids, v = knapsack_optimal(scaled, budget)
        prob_sweep.append({"probability_factor": factor,
                           "expected_revenue_inr": round(v, 2),
                           "leads": sorted(ids)})
    result["sensitivity_probability"] = prob_sweep

    # Value of one more selling hour at the margin
    base_val = knapsack_optimal(leads, budget)[1]
    marginal = []
    for extra in [0.5, 1.0, 2.0]:
        v = knapsack_optimal(leads, budget + extra)[1]
        marginal.append({"extra_hours": extra,
                         "added_expected_revenue_inr": round(v - base_val, 2),
                         "per_hour_inr": round((v - base_val) / extra, 2)})
    result["marginal_value_of_hours"] = marginal

    import os
    os.makedirs(os.path.dirname(out_prefix), exist_ok=True)
    with open(out_prefix + ".json", "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
    return result


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "leads.csv"
    res = run(path)
    print(json.dumps({k: res[k] for k in
                      ["hours_available", "optimal", "baseline_density", "baseline_value_only",
                       "fractional_upper_bound_inr", "gap_to_upper_bound_pct", "optimality_check"]},
                     indent=2))
    print("\nSensitivity to hours:")
    for row in res["sensitivity_hours"]:
        print("  %4.1f h -> INR %10.0f  leads %s" % (row["hours"], row["expected_revenue_inr"],
                                                     ",".join(row["leads"])))
    print("\nSensitivity to close probability:")
    for row in res["sensitivity_probability"]:
        print("  x%.1f -> INR %10.0f  leads %s" % (row["probability_factor"],
                                                   row["expected_revenue_inr"], ",".join(row["leads"])))
    print("\nMarginal value of an extra hour:")
    for row in res["marginal_value_of_hours"]:
        print("  +%.1f h -> +INR %.0f (INR %.0f/hour)" % (row["extra_hours"],
                                                          row["added_expected_revenue_inr"],
                                                          row["per_hour_inr"]))
