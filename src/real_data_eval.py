"""Evaluate the saving-goal calculator on real student bank-transaction data.

Data: SAVINGS Trial (Mendeley Data, doi:10.17632/3knnrb8x6d.1, CC BY 4.0).
224 university students (Warwick, UK and Monash, Australia), ~3 months of
anonymised transactions, randomised to Control / Habit / Goal-setting arms.

Each student becomes one calculator profile:
  income        = money in per 30 days  (sum of `debit` / observed days * 30)
  essential     = money out per 30 days (sum of `credit` / observed days * 30)
Amounts are converted to GBP (AUD x AUD_GBP) and rounded to whole pounds.

Scenario (same structure as the KZT benchmark): save a goal of GOAL GBP while
considering a purchase paid as K instalments of P GBP.

Outputs: data/processed/real_profiles.csv, data/processed/real_results.json,
paper/figures/real_data.pdf
Run: python -m src.real_data_eval
"""
from __future__ import annotations

import json
import math
import timeit
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.mentor_preview import plan_preview
from src.task3_benchmark import load_profiles as load_synthetic

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'real' / 'SAVINGSTrial.csv'
PROC = ROOT / 'data' / 'processed'
FIG = ROOT / 'paper' / 'figures'

AUD_GBP = 0.58          # approx. 2017-2018 average exchange rate
MIN_DAYS = 28           # need at least ~one month of history
GOAL, K, P = 1000, 4, 150
SEED = 3242
B = 5000                # bootstrap resamples
ARMS = {1: 'Control', 2: 'Habit', 3: 'Goal-setting'}


def load_profiles() -> pd.DataFrame:
    d = pd.read_csv(RAW, encoding='latin-1')
    g = d.groupby('id').agg(site=('site', 'first'), group=('group', 'first'),
                            days=('days', 'max'), inflow=('debit', 'sum'),
                            outflow=('credit', 'sum'), n_tx=('amount', 'size'),
                            age=('age', 'first'))
    n_all = len(g)
    g = g[g.days >= MIN_DAYS].copy()
    fx = np.where(g.site == 0, AUD_GBP, 1.0)
    g['income'] = (g.inflow * fx / g.days * 30).round().astype(int)
    g['essential_spend'] = (g.outflow * fx / g.days * 30).round().astype(int)
    g['free'] = g.income - g.essential_spend
    g['arm'] = g.group.map(ARMS)
    g.attrs['n_all'] = n_all
    return g


def simulate(free: int, goal: int, p: int, purchase: bool):
    """Independent month-by-month reference for both timelines."""
    if goal == 0:
        return 0
    if free <= 0 or (purchase and free < p):
        return None
    saved, month = 0, 0
    while saved < goal:
        month += 1
        saved += free - (p if purchase and month <= K else 0)
    return month


def run_calc(income: int, spend: int) -> dict:
    return plan_preview(income=max(0, income), essential_spend=max(0, spend),
                        existing_payments=0, target=GOAL, already_saved=0,
                        installments=K, installment_payment=P)


def branch(free: int) -> str:
    h = free - P
    if free <= 0:
        return 'no surplus (F<=0)'
    if h < 0:
        return 'instalment unaffordable (H<0)'
    if h > 0 and GOAL <= K * h:
        return 'goal during instalments'
    return 'goal after instalments'


def evaluate(g: pd.DataFrame, scale: float = 1.0) -> pd.DataFrame:
    rows = []
    for sid, r in g.iterrows():
        inc = int(round(r.income * scale))
        out = run_calc(inc, int(r.essential_spend))
        rows.append(dict(id=sid, without=out['months_to_goal_without_purchase'],
                         with_=out['months_to_goal_with_installments'],
                         warn=out['affordability_warning']))
    return pd.DataFrame(rows).set_index('id')


def verify(g: pd.DataFrame) -> int:
    bad = 0
    for _, r in g.iterrows():
        out = run_calc(int(r.income), int(r.essential_spend))
        f = max(0, int(r.income)) - max(0, int(r.essential_spend))
        if out['months_to_goal_without_purchase'] != simulate(f, GOAL, P, False):
            bad += 1
        if out['months_to_goal_with_installments'] != simulate(f, GOAL, P, True):
            bad += 1
    return bad


def boot_diff(a: np.ndarray, b: np.ndarray, rng) -> tuple[float, float, float]:
    """Median difference a-b with percentile bootstrap 95% CI (independent arms)."""
    est = float(np.median(a) - np.median(b))
    ds = [np.median(rng.choice(a, a.size)) - np.median(rng.choice(b, b.size)) for _ in range(B)]
    lo, hi = np.percentile(ds, [2.5, 97.5])
    return est, float(lo), float(hi)


def latency(g: pd.DataFrame) -> dict:
    prof = [(int(r.income), int(r.essential_spend)) for _, r in g.iterrows()]
    t = timeit.repeat(lambda: [run_calc(i, s) for i, s in prof], number=20, repeat=5)
    per = np.array(t) / (20 * len(prof)) * 1e6
    return dict(us_per_profile_median=float(np.median(per)), us_min=float(per.min()),
                us_max=float(per.max()), n_profiles=len(prof))


def summarise(ev: pd.DataFrame) -> dict:
    w, h = ev.without, ev.with_
    both = ev.dropna(subset=['without', 'with_'])
    return dict(reachable_without=float(w.notna().mean()), reachable_with=float(h.notna().mean()),
                median_months_without=float(w.median()) if w.notna().any() else None,
                median_months_with=float(h.median()) if h.notna().any() else None,
                median_delay_months=float((both.with_ - both.without).median()) if len(both) else None,
                warning_share=float(ev.warn.mean()))


def synthetic_vs_real(g: pd.DataFrame) -> dict:
    """Scale-free comparison: everything as a share of monthly income.

    The synthetic KZT scenario (payment 6000, goal R) is rescaled to the real data
    by the ratio of median incomes, so both use the same payment/income and goal/income.
    """
    S = pd.DataFrame(load_synthetic())
    S['F'] = S.income - S.essential_spend - S.existing_payments
    S['R'] = (S.target - S.already_saved).clip(lower=0)
    p_share = 6000 / S.income.median()
    g_share = float((S.R / S.income).median())
    mi = float(g.income.median())
    p, goal = int(round(p_share * mi)), int(round(g_share * mi))
    wo = w = 0
    for _, r in g.iterrows():
        o = plan_preview(income=max(0, int(r.income)), essential_spend=max(0, int(r.essential_spend)),
                         existing_payments=0, target=goal, already_saved=0, installments=K, installment_payment=p)
        wo += o['months_to_goal_without_purchase'] is not None
        w += o['months_to_goal_with_installments'] is not None
    rate = lambda D: float((D.F / D.income.where(D.income > 0)).median())
    gr = g.assign(F=g.free)
    return dict(payment_share_of_income=p_share, goal_share_of_income=g_share, scaled_payment_gbp=p, scaled_goal_gbp=goal,
                synthetic=dict(n=len(S), share_F_positive=float((S.F > 0).mean()), median_savings_rate=rate(S),
                               feasible_with_purchase=float(((S.F > 0) & (S.F >= 6000)).mean())),
                real=dict(n=len(g), share_F_positive=float((g.free > 0).mean()), median_savings_rate=rate(gr),
                          feasible_without_scaled=wo / len(g), feasible_with_scaled=w / len(g)))


def figure(g: pd.DataFrame, ev: pd.DataFrame) -> None:
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.6))
    for col, lab, ls in [('without', 'saving only', '-'), ('with_', f'with {K}x£{P} instalments', '--')]:
        v = np.sort(ev[col].dropna().values)
        ax[0].step(v, np.arange(1, v.size + 1) / len(ev), where='post', ls=ls, label=lab, color='k')
    ax[0].set_xscale('log'); ax[0].set_xlabel(f'months to reach £{GOAL} goal')
    ax[0].set_ylabel('share of students'); ax[0].legend(fontsize=7, frameon=False)
    ax[0].set_title('(a) goal timelines, N=%d' % len(ev), fontsize=8)
    for arm, c in zip(ARMS.values(), ['0.6', '0.35', 'k']):
        v = g.loc[g.arm == arm, 'free'].clip(-1500, 1500)
        ax[1].hist(v, bins=25, histtype='step', color=c, label=f'{arm} (n={len(v)})')
    ax[1].axvline(0, color='0.5', lw=0.6); ax[1].axvline(P, color='0.5', lw=0.6, ls=':')
    ax[1].set_xticks([-1500, -750, 0, 750, 1500]); ax[1].set_xlabel('monthly surplus F (£, clipped ±1500)'); ax[1].legend(fontsize=6, frameon=False)
    ax[1].set_title('(b) surplus by trial arm', fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / 'real_data.pdf'); plt.close(fig)


def main() -> None:
    PROC.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    g = load_profiles()
    g[['site', 'arm', 'days', 'n_tx', 'income', 'essential_spend', 'free']].to_csv(PROC / 'real_profiles.csv')
    ev = evaluate(g)
    res = dict(n_students_in_file=g.attrs['n_all'], n_used=len(g), min_days=MIN_DAYS,
               scenario=dict(goal_gbp=GOAL, installments=K, payment_gbp=P, aud_gbp=AUD_GBP),
               income_median=float(g.income.median()), spend_median=float(g.essential_spend.median()),
               free_median=float(g.free.median()), share_free_positive=float((g.free > 0).mean()),
               base=summarise(ev),
               branches=g.free.map(branch).value_counts().to_dict(),
               sensitivity={f'income_{round((s - 1) * 100):+d}%': summarise(evaluate(g, s)) for s in (0.9, 1.1)},
               verification_mismatches=verify(g), latency=latency(g))
    arms = {}
    for arm in ('Habit', 'Goal-setting'):
        est, lo, hi = boot_diff(g.loc[g.arm == arm, 'free'].values, g.loc[g.arm == 'Control', 'free'].values, rng)
        arms[f'{arm}_minus_Control_median_surplus'] = dict(est=est, ci95=[lo, hi])
    res['arms'] = arms
    res['by_arm'] = g.groupby('arm').agg(n=('free', 'size'), free_median=('free', 'median'),
                                         positive=('free', lambda x: float((x > 0).mean()))).to_dict('index')
    res['synthetic_vs_real'] = synthetic_vs_real(g)
    figure(g, ev)
    (PROC / 'real_results.json').write_text(json.dumps(res, indent=2, default=float), encoding='utf-8')
    print(json.dumps(res, indent=1, default=lambda x: round(float(x), 3)))


if __name__ == '__main__':
    main()
