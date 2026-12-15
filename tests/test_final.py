import unittest

import pandas as pd

from src.final_benchmark import month_sim
from src.mentor_preview import plan_preview
from src.task3_benchmark import load_profiles
from src.verify_calculator import check, grid, simulate


class FinalTests(unittest.TestCase):
    def test_calculator_matches_reference_on_workload_and_grid(self):
        for p in load_profiles() + list(grid()):
            self.assertEqual(check(p), [], p)

    def test_boundary_free_equals_payment(self):
        # F = p: nothing saved during installments, saving resumes afterwards.
        self.assertEqual(simulate(6000, 12000, True), 6)
        self.assertEqual(plan_preview(income=6000, essential_spend=0, existing_payments=0,
                                      target=12000, already_saved=0)['months_to_goal_with_installments'], 6)

    def test_month_sim_comparator_returns_same_timelines(self):
        keys = ['months_to_goal_without_purchase', 'months_to_goal_with_installments', 'affordability_warning']
        for p in load_profiles():
            a, b = plan_preview(**p), month_sim(p)
            self.assertEqual([a[k] for k in keys], [b[k] for k in keys])

    def test_persona_answers_complete_and_in_range(self):
        df = pd.read_csv('data/llm_personas/llm_responses.csv', encoding='utf-8-sig')
        self.assertEqual(len(df), 120)
        self.assertEqual(df.group.value_counts().to_dict(), {'A': 40, 'B': 40, 'C': 40})
        for c in ['goal_attainability_pre', 'goal_attainability_post', 'purchase_intention_post', 'headphone_need']:
            self.assertTrue(df[c].between(1, 7).all(), c)
        # one session sees one condition only
        self.assertTrue((df.groupby('session').group.nunique() == 1).all())


if __name__ == '__main__':
    unittest.main()
