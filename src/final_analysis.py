"""Final-exam analysis: benchmark statistics, LLM-persona contrasts, figures.

Benchmark (data/raw/final): medians with hierarchical bootstrap CIs (resample
sessions, then repeat blocks within sessions), paired Proposed-Baseline and
Proposed/MonthSim differences within the same repeat block, a fit
time = a + b*n, and the single-profile latency against the 1 ms requirement.

LLM personas (data/llm_personas/llm_responses.csv): planned contrasts C-B on the
attainability change and B-A on purchase intention, with session-cluster
bootstrap CIs; the same contrasts from the rule-based generator for the same
personas; the headphone-need association; a sensitivity analysis without the two
sessions that broke the pre/post order.

Run: python -m src.final_analysis
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'reports/figures'
PROC = ROOT / 'data/processed'
B = 2000
REQUIREMENT_US = 1000.0  # pre-registered: single-profile calculator latency < 1 ms
METHODS = ['Baseline', 'Proposed', 'MonthSim']
COLORS = {'Baseline': '#2f5d8a', 'Proposed': '#c8553d', 'MonthSim': '#6a8d3a'}


# ---------------------------------------------------------------- benchmark
def load_bench() -> pd.DataFrame:
    files = sorted((ROOT / 'data/raw/final').glob('session_*.jsonl'))
    files = [f for f in files if not f.name.endswith('_meta.json')]
    df = pd.concat([pd.read_json(f, lines=True) for f in files], ignore_index=True)
    df = df[df.phase == 'benchmark'].copy()
    df['us'] = df.latency_ns / 1000
    return df


def cube(df: pd.DataFrame, col: str = 'us'):
    """{(load, method): array[session, repeat]} of successful timings (complete grid required)."""
    out = {}
    for (load, method), g in df[df.ok].groupby(['load', 'method']):
        m = g.pivot(index='session', columns='repeat', values=col)
        if m.isna().any().any():
            raise ValueError(f'incomplete grid for {load}/{method}')
        out[(load, method)] = m.to_numpy()
    return out


def boot_index(S: int, R: int, rng):
    """Hierarchical bootstrap: sessions with replacement, then repeat blocks within each session."""
    si = rng.integers(0, S, size=(B, S))
    ri = rng.integers(0, R, size=(B, S, R))
    return si, ri


def gather(arr, si, ri):
    return arr[si[..., None], ri].reshape(B, -1)


def bench_summary(df: pd.DataFrame):
    rng = np.random.default_rng(3242)
    c = cube(df)
    S, R = next(iter(c.values())).shape
    si, ri = boot_index(S, R, rng)  # same draws for every cell keeps comparisons paired
    loads = sorted({k[0] for k in c})
    rows = []
    for (load, method), arr in sorted(c.items()):
        boot = np.median(gather(arr, si, ri), axis=1)
        sess = np.median(arr, axis=1)
        flat = arr.ravel()
        g = df[(df.load == load) & (df.method == method)]
        rows.append(dict(load=load, method=method, attempts=len(g), errors=int((~g.ok).sum()),
                         median_us=np.median(flat), p25_us=np.percentile(flat, 25), p75_us=np.percentile(flat, 75),
                         ci_low_us=np.percentile(boot, 2.5), ci_high_us=np.percentile(boot, 97.5),
                         session_median_min_us=sess.min(), session_median_max_us=sess.max(),
                         per_profile_us=np.median(flat) / load))
    summary = pd.DataFrame(rows)

    paired = []
    for load in loads:
        P_, Bl, M = c[(load, 'Proposed')], c[(load, 'Baseline')], c[(load, 'MonthSim')]
        row = dict(load=load)
        for name, arr in [('diff_PB', P_ - Bl), ('ratio_PB', P_ / Bl), ('ratio_MP', M / P_)]:
            boot = np.median(gather(arr, si, ri), axis=1)
            row.update({f'{name}_median': np.median(arr), f'{name}_ci_low': np.percentile(boot, 2.5),
                        f'{name}_ci_high': np.percentile(boot, 97.5)})
        paired.append(row)
    paired = pd.DataFrame(paired)

    fits = {}
    x = np.array(loads, dtype=float)
    for method in METHODS:
        point = np.array([np.median(c[(l, method)]) for l in loads])
        b, a = np.polyfit(x, point, 1)
        meds = np.stack([np.median(gather(c[(l, method)], si, ri), axis=1) for l in loads])  # (L, B)
        coefs = np.polyfit(x, meds, 1)  # (2, B): slope, intercept
        fits[method] = dict(a_us=a, b_us_per_profile=b,
                            a_ci=list(np.percentile(coefs[1], [2.5, 97.5])),
                            b_ci=list(np.percentile(coefs[0], [2.5, 97.5])))
    single = summary[(summary.load == 1) & (summary.method == 'Proposed')].iloc[0]
    fits['requirement'] = dict(threshold_us=REQUIREMENT_US, single_profile_median_us=single.median_us,
                               single_profile_ci_high_us=single.ci_high_us,
                               met=bool(single.ci_high_us < REQUIREMENT_US))
    return summary, paired, fits


def bench_figure(summary: pd.DataFrame, fits: dict) -> None:
    fig, ax = plt.subplots(figsize=(3.5, 2.5))
    for m in METHODS:
        s = summary[summary.method == m].sort_values('load')
        ax.errorbar(s.load, s.median_us, yerr=[s.median_us - s.ci_low_us, s.ci_high_us - s.median_us],
                    marker='o', ms=3.5, lw=1.2, capsize=3, color=COLORS[m],
                    label={'Baseline': 'Generic reminder', 'Proposed': 'Calculator',
                           'MonthSim': 'Month-by-month sim.'}[m])
    ax.axhline(REQUIREMENT_US, ls='--', lw=0.8, color='grey')
    ax.text(1.1, REQUIREMENT_US * 1.25, '1 ms requirement (one profile)', fontsize=6.5, color='grey')
    ax.set(xscale='log', yscale='log', xlabel='Profiles per batch', ylabel='Median batch latency (µs)')
    ax.legend(fontsize=6.5, frameon=False)
    ax.grid(alpha=.25, which='major')
    fig.tight_layout()
    for ext in ('pdf', 'png'):
        fig.savefig(FIG / f'final_latency_vs_load.{ext}', dpi=300)
    plt.close(fig)


# ---------------------------------------------------------------- personas
def cluster_contrast(df, col, g1, g0, rng):
    """Difference in means g1-g0; CI resamples sessions within group, then personas within session."""
    def draw(group):
        d = df[df.group == group]
        sess = d.session.unique()
        parts = []
        for s in rng.choice(sess, len(sess)):
            x = d.loc[d.session == s, col].to_numpy()
            parts.append(rng.choice(x, len(x)))
        return np.concatenate(parts).mean()
    est = df.loc[df.group == g1, col].mean() - df.loc[df.group == g0, col].mean()
    boot = np.array([draw(g1) - draw(g0) for _ in range(B)])
    # permutation p-value at the session level is too coarse with 4 sessions; use persona-level permutation
    x1, x0 = df.loc[df.group == g1, col].to_numpy(), df.loc[df.group == g0, col].to_numpy()
    pooled = np.concatenate([x1, x0])
    perm = []
    for _ in range(B):
        rng.shuffle(pooled)
        perm.append(pooled[:len(x1)].mean() - pooled[len(x1):].mean())
    p = (np.sum(np.abs(perm) >= abs(est)) + 1) / (B + 1)
    sd = np.sqrt((x1.var(ddof=1) + x0.var(ddof=1)) / 2)
    return dict(estimate=est, ci_low=np.percentile(boot, 2.5), ci_high=np.percentile(boot, 97.5),
                p_perm=p, cohens_d=est / sd if sd > 0 else np.nan)


def persona_analysis():
    df = pd.read_csv(ROOT / 'data/llm_personas/llm_responses.csv', encoding='utf-8-sig')
    rng = np.random.default_rng(3247)
    res = dict(n=len(df), n_per_group=df.group.value_counts().sort_index().to_dict())
    res['group_means'] = df.groupby('group')[['goal_attainability_pre', 'goal_change', 'saving_change',
                                              'purchase_intention_post', 'headphone_need',
                                              'total_cost_correct']].mean().round(3).to_dict()
    res['group_sd'] = df.groupby('group')[['goal_change', 'purchase_intention_post']].std().round(3).to_dict()
    res['share_goal_change_zero'] = float((df.goal_change == 0).mean())
    llm = dict(primary_C_minus_B_goal_change=cluster_contrast(df, 'goal_change', 'C', 'B', rng),
               secondary_B_minus_A_purchase=cluster_contrast(df, 'purchase_intention_post', 'B', 'A', rng))
    rule = dict(primary_C_minus_B_goal_change=cluster_contrast(df, 'rule_goal_change', 'C', 'B', rng),
                secondary_B_minus_A_purchase=cluster_contrast(df, 'rule_purchase_intention', 'B', 'A', rng))
    res['llm_contrasts'], res['rule_contrasts'] = llm, rule
    res['sd_llm_vs_rule'] = dict(goal_change=[df.goal_change.std(), df.rule_goal_change.std()],
                                 purchase=[df.purchase_intention_post.std(), df.rule_purchase_intention.std()])
    clean = df[~df.protocol_deviation]
    res['sensitivity_without_B3_C3'] = dict(
        n=len(clean),
        primary_C_minus_B_goal_change=cluster_contrast(clean, 'goal_change', 'C', 'B', rng),
        secondary_B_minus_A_purchase=cluster_contrast(clean, 'purchase_intention_post', 'B', 'A', rng))
    # Headphone need: does it explain purchase intention beyond the condition?
    X = np.column_stack([np.ones(len(df)), df.headphone_need, df.group.eq('B'), df.group.eq('C')]).astype(float)
    y = df.purchase_intention_post.to_numpy(float)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    r2 = 1 - ((y - X @ beta) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    Xg = X[:, [0, 2, 3]]
    bg, *_ = np.linalg.lstsq(Xg, y, rcond=None)
    r2g = 1 - ((y - Xg @ bg) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    res['need_model'] = dict(coef_need=beta[1], coef_B=beta[2], coef_C=beta[3], r2_with_need=r2,
                             r2_condition_only=r2g,
                             corr_need_purchase=float(df[['headphone_need', 'purchase_intention_post']].corr().iloc[0, 1]),
                             need_answer_vs_input_corr=float(df[['headphone_need', 'headphone_need_input']].corr().iloc[0, 1]))
    df['deficit'] = df.monthly_available_kzt < 6000
    res['deficit_personas'] = dict(n=int(df.deficit.sum()),
                                   mean_purchase=df.loc[df.deficit, 'purchase_intention_post'].mean(),
                                   mean_purchase_others=df.loc[~df.deficit, 'purchase_intention_post'].mean())
    res['empty_confusion_share'] = float(df.confusion_comment_ru.fillna('').str.strip().eq('').mean())
    return df, res


def persona_figure(df: pd.DataFrame, res: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.4))
    ax = axes[0]
    labels = ['C−B attainability\nchange', 'B−A purchase\nintention']
    keys = ['primary_C_minus_B_goal_change', 'secondary_B_minus_A_purchase']
    for i, (src, col, off) in enumerate([('rule_contrasts', '#8c8c8c', -0.12), ('llm_contrasts', '#c8553d', 0.12)]):
        for j, k in enumerate(keys):
            c = res[src][k]
            ax.errorbar(j + off, c['estimate'], yerr=[[c['estimate'] - c['ci_low']], [c['ci_high'] - c['estimate']]],
                        fmt='o', color=col, capsize=3, ms=4,
                        label=('Rule-based generator' if src == 'rule_contrasts' else 'LLM personas') if j == 0 else None)
    ax.axhline(0, color='black', lw=0.6)
    ax.set_xticks([0, 1], labels, fontsize=7)
    ax.set_ylabel('Difference (scale points)', fontsize=7)
    ax.legend(fontsize=6.5, frameon=False)
    ax.set_title('Planned contrasts, same 120 profiles', fontsize=7.5)
    ax = axes[1]
    jitter = np.random.default_rng(1).uniform(-0.18, 0.18, len(df))
    for g, col in zip('ABC', ['#2f5d8a', '#e0a030', '#c8553d']):
        d = df[df.group == g]
        ax.scatter(d.headphone_need + jitter[d.index], d.purchase_intention_post + jitter[::-1][d.index],
                   s=9, alpha=.7, color=col, label=f'Group {g}')
    ax.set(xlabel='Stated headphone need (1–7)', ylabel='Purchase intention (1–7)')
    ax.xaxis.label.set_size(7); ax.yaxis.label.set_size(7)
    ax.set_title(f"Need vs. purchase (r = {res['need_model']['corr_need_purchase']:.2f})", fontsize=7.5)
    ax.legend(fontsize=6.5, frameon=False, loc='upper left')
    for a in axes:
        a.tick_params(labelsize=7)
        a.grid(alpha=.25)
    fig.tight_layout()
    for ext in ('pdf', 'png'):
        fig.savefig(FIG / f'final_personas.{ext}', dpi=300)
    plt.close(fig)


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    df = load_bench()
    summary, paired, fits = bench_summary(df)
    summary.to_csv(PROC / 'final_benchmark_summary.csv', index=False)
    paired.to_csv(PROC / 'final_benchmark_paired.csv', index=False)
    bench_figure(summary, fits)
    pdf, pres = persona_analysis()
    persona_figure(pdf, pres)
    out = dict(benchmark_fits=fits, personas=pres)
    (PROC / 'final_results.json').write_text(json.dumps(out, indent=2, ensure_ascii=False, default=float),
                                              encoding='utf-8')
    pd.set_option('display.width', 200)
    print(summary.round(3).to_string(index=False))
    print(paired.round(3).to_string(index=False))
    print(json.dumps(out, indent=1, ensure_ascii=False, default=lambda x: round(float(x), 4)))


if __name__ == '__main__':
    main()
