# Response to reviewers — P821 (final camera-ready)

Locations refer to the final paper (`paper/main.tex`). R1 = Review 1 (Major Revision), R2 = Review 2 (Minor Revision).

| Comment | What we changed | Where |
|---|---|---|
| R1-M1 framing does not match evidence | Title, abstract and introduction reframed around three technical questions (correctness, cost, real-data evaluation). Behavioural literature cut from 12 to 5 references that justify the design. RQ1–RQ4 remain explicitly open. Replaced rule-generated answers with a real-data evaluation on 223 students' bank transactions from the public SAVINGS Trial (Mendeley, CC BY 4.0); an earlier LLM-persona pre-test is archived but not reported (we did not survey students ourselves: a randomized survey on personal budgets needs consent, recruitment and ethical review, which this project did not include; stated as a limitation). | Abstract, §I, §II-E, §IV |
| R1-M2 no practical-significance criterion | Requirement fixed before the new run: single profile < 1 ms. Single-profile latency reported (16 µs, CI upper bound 25 µs). | §II-C, §III-B |
| R1-M3 Baseline not a meaningful comparator | Added MonthSim, which returns the same timelines. Ratio removed from abstract; paired within-block difference and ratio reported with hierarchical CIs. | §II-C, Table II, §III-B |
| R1-M4, R2-M1 correctness weakly tested | Independent month-by-month reference compared with both timelines on all 330 profiles and a 97-case boundary grid (H=0, F=p, F<p, R=kH, R=kH+1, completed goal with unaffordable payment). 0 mismatches. Branch counts of Eq. (3): 244 / 44 / 42. Loader correction covered because the workload passes through `load_profiles`. Kept outside the timed interval. | §II-B, §III-A, `src/verify_calculator.py`, `tests/test_final.py` |
| R1-M5, R2-M2 one session, independence | Five fresh-process sessions; GC disabled in the timed region; hierarchical bootstrap (sessions, then blocks); paired differences; CPU model, RAM, power plan and commit recorded. | Table I, §II-C, `data/raw/final/` |
| R1-M6 scaling from three points | Loads 1–10,000; fit a + b·n with CIs: b = 1.27 µs/profile, a = 23 µs. | §III-B, Table II, Fig. 1 |
| R1-M7, R2-M3 generator under-described | Ranges and distributions given; workload described as stress-test, not Almaty-calibrated; every seed labelled by purpose. Survey fields no longer enter the benchmark section. | §II-D, Table I |
| R1-M8, R2-M4, R2-m1 reproducibility, footnote | Footnote gives the URL, release tag and the benchmark commit (`d901d04`, clean tree). `python run_final.py` rebuilds every number and figure; `--measure` re-runs the benchmark. | Footnote, README |
| R1-m1 Table I placement | Table I placed next to its first citation. | §II-C |
| R1-m2 stable-budget assumption | Stated as a conditional calculation, not a forecast. ±10% income sensitivity added on real budgets: feasible share 41% → 18% / 75%. | §II-A, §III-C, Table III |
| R1-m3 CPU name | Intel Core i5-13420H, 15.7 GB RAM. | Table I |
| R1-m4 abstract too detailed | Measurement details moved to Methods. | Abstract |
| R1-m5, R2-m4 labels and log axes | One naming (Baseline / Proposed / MonthSim; "personalized" mapped once). Axis in µs, larger caps. | §II-C, Fig. 1 |
| R1-m6 unsupported design principle | Removed. | — |
| R2-m2 overbars in Eq. 1 | The group-mean contrast with overbars belonged to the survey design, which is no longer reported; the final paper has no overbar notation. Every symbol in Eqs. 1–3 is defined in §II-A. | §II-A |
| R2-m5 cost comparison relevance | Shown that cost is dominated by validation and output construction (MonthSim is 0.54× the calculator); framed as component feasibility. | §III-B, §IV |
| R2-m6 RQ1/RQ3 analyses | RQ1 (attainability) is now analysed on real budgets: share of students for whom the goal is feasible with/without the installment, and the delay. RQ3 (moderation by baseline attainability) is approximated by the ±10% income sensitivity. Framing effects on people remain open. | §III-C, §IV |

## Update (final-exam-v2): real student data

| Reviewer point | Change | Where |
|---|---|---|
| R1/R2: synthetic budgets are not calibrated; label them | Synthetic profiles kept only as a stress test; TQ3 is now an evaluation on 223 real student budgets (SAVINGS Trial). | §I, §II-E, §III-C, Table III, Fig. 1 |
| R1: sensitivity ±10% income | Feasible share 41% → 18% (−10%) / 75% (+10%). | §III-C, Table III |
| R1/R2: verify both timelines | Real profiles also checked against the month-by-month reference: 0 mismatches. | §III-C |
| R1/R2: reproducibility | `python run_final.py` now also runs `src/real_data_eval.py`; data file in `data/real/`; release `final-exam-v2`. | README, footnote |
