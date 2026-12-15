"""Independent verification of the calculator (reviewer comments R1-M4, R2-M1).

Compares both returned timelines of plan_preview with a month-by-month cash
simulation written separately from Eqs. (3)-(4), on (a) all 330 workload
profiles and (b) an exhaustive grid that includes the boundary cases H = 0,
F = p, F < p, R = kH and R = kH + 1. Also counts which branch of Eq. (4)
each workload profile reaches. Nothing here is timed.

Run: python -m src.verify_calculator
"""
from __future__ import annotations

import itertools
import json
from collections import Counter
from pathlib import Path

from src.mentor_preview import plan_preview
from src.task3_benchmark import load_profiles

ROOT = Path(__file__).resolve().parents[1]
K, P = 4, 6000
MAX_MONTHS = 1_000_000


def simulate(free: int, goal: int, purchase: bool):
    """Month-by-month reference: add what is left each month until the goal is met."""
    if goal == 0:
        return 0
    if free <= 0 or (purchase and free < P):
        return None  # nothing can be saved, or the installment is unaffordable
    saved, month = 0, 0
    while saved < goal:
        month += 1
        saved += free - (P if purchase and month <= K else 0)
        if month > MAX_MONTHS:
            raise RuntimeError('simulation did not terminate')
    return month


def branch(free: int, goal: int) -> str:
    """Which case of Eq. (4) applies (top to bottom)."""
    h = free - P
    if goal == 0:
        return 'R=0 (goal reached)'
    if free <= 0 or h < 0:
        return 'infeasible (F<=0 or H<0)'
    if h > 0 and goal <= K * h:
        return 'reached during installments'
    return 'reached after installments'


def check(profile: dict) -> list[str]:
    r = plan_preview(**profile)
    free = profile['income'] - profile['essential_spend'] - profile['existing_payments']
    goal = max(0, profile['target'] - profile['already_saved'])
    errors = []
    for purchase, key in [(False, 'months_to_goal_without_purchase'), (True, 'months_to_goal_with_installments')]:
        expected = simulate(free, goal, purchase)
        if r[key] != expected:
            errors.append(f'{key}: got {r[key]}, expected {expected}')
    if r['affordability_warning'] != (free - P < 0):
        errors.append('warning flag')
    return errors


def grid():
    """Exhaustive small grid around every boundary of Eq. (4)."""
    frees = [-6000, -1, 0, 1, 5999, 6000, 6001, 7000, 12000, 25000]
    goals = [0, 1, 999, 1000, 4000, 4001, 24000, 24001, 100000]
    for free, goal in itertools.product(frees, goals):
        income = max(free, 0) + 50000
        essential = income - free
        yield dict(income=income, essential_spend=essential, existing_payments=0, target=goal, already_saved=0)
    for free in [6001, 7000, 12000]:  # R = kH and R = kH + 1 exactly
        h = free - P
        for goal in [K * h, K * h + 1]:
            yield dict(income=free, essential_spend=0, existing_payments=0, target=goal, already_saved=0)
    # Goal already reached while the installment is unaffordable: timeline 0, warning on.
    yield dict(income=3000, essential_spend=0, existing_payments=0, target=10000, already_saved=20000)


def main() -> dict:
    profiles = load_profiles()
    workload_mismatches = {i: e for i, p in enumerate(profiles) if (e := check(p))}
    grid_cases = list(grid())
    grid_mismatches = {i: e for i, p in enumerate(grid_cases) if (e := check(p))}
    branches = Counter(branch(p['income'] - p['essential_spend'] - p['existing_payments'],
                              max(0, p['target'] - p['already_saved'])) for p in profiles)
    result = dict(workload_profiles=len(profiles), workload_timeline_mismatches=len(workload_mismatches),
                  grid_cases=len(grid_cases), grid_mismatches=len(grid_mismatches),
                  eq4_branch_counts=dict(sorted(branches.items())),
                  warning_profiles=sum(p['income'] - p['essential_spend'] - p['existing_payments'] < P
                                       for p in profiles),
                  details=dict(workload=workload_mismatches, grid=grid_mismatches))
    out = ROOT / 'data/processed/calculator_verification.json'
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'details'}, indent=2, ensure_ascii=False))
    return result


if __name__ == '__main__':
    main()
