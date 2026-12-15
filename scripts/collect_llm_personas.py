"""Merge raw LLM-persona answers into one CSV and check them.

Checks: every persona has both files, values are in range, and records the
protocol deviations self-reported by the sessions (see docs/llm_persona_protocol.md).
Run: python scripts/collect_llm_personas.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data/llm_personas'
# Self-reported by the sessions at hand-back (verbatim notes in docs/llm_persona_protocol.md).
DEVIATIONS = {
    'B3': 'all profiles and cards read before any answer was saved',
    'C3': 'cards opened before pre answers were saved',
}
SCALES = ['goal_attainability_pre', 'saving_intention_pre', 'headphone_need', 'goal_attainability_post',
          'saving_intention_post', 'purchase_intention_post']


def main() -> None:
    manifest = json.loads((BASE / 'manifest.json').read_text(encoding='utf-8'))['personas']
    source = pd.read_csv(ROOT / 'data/synthetic/synthetic_responses_330.csv', encoding='utf-8-sig')
    source = source.set_index('participant_id')
    rows, problems = [], []
    for m in manifest:
        d = BASE / 'raw' / m['batch']
        pre_f, post_f = d / f"{m['participant_id']}_pre.json", d / f"{m['participant_id']}_post.json"
        if not (pre_f.exists() and post_f.exists()):
            problems.append(f"missing files for {m['participant_id']}")
            continue
        row = {**json.loads(pre_f.read_text(encoding='utf-8')), **json.loads(post_f.read_text(encoding='utf-8'))}
        row.update(group=m['group'], session=m['batch'], protocol_deviation=m['batch'] in DEVIATIONS,
                   pre_written_before_post=pre_f.stat().st_mtime <= post_f.stat().st_mtime)
        s = source.loc[m['participant_id']]
        row.update(monthly_available_kzt=int(s.monthly_income_kzt - s.monthly_essential_kzt),
                   headphone_need_input=int(s.headphone_need), rule_goal_change=int(s.goal_change),
                   rule_purchase_intention=int(s.purchase_intention_post))
        for c in SCALES:
            if not (isinstance(row.get(c), int) and 1 <= row[c] <= 7):
                problems.append(f"{m['participant_id']}: {c}={row.get(c)}")
        rows.append(row)
    df = pd.DataFrame(rows)
    df['goal_change'] = df.goal_attainability_post - df.goal_attainability_pre
    df['saving_change'] = df.saving_intention_post - df.saving_intention_pre
    df['total_cost_correct'] = df.total_cost_estimate_kzt == 24000
    df.to_csv(BASE / 'llm_responses.csv', index=False, encoding='utf-8-sig')
    print(f'{len(df)} personas merged; problems: {len(problems)}')
    for p in problems:
        print(' ', p)
    if problems:
        sys.exit(1)


if __name__ == '__main__':
    main()
