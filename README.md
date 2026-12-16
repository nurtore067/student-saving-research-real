# A Verified Saving-Goal Calculator for Student Installment Decisions

**Gumar Nurtore and Kydyralina Akniet — Narxoz University, Research Methods, Final Exam (P821)**

> Real-data version of [nurtore067/student-saving-research](https://github.com/nurtore067/student-saving-research) (full history kept). The original repository keeps the synthetic/LLM-persona version.

A deterministic calculator that tells a student how many months a saving goal takes with and without a
four-payment purchase, plus three checks: independent verification (TQ1), a multi-session execution-cost
benchmark (TQ2), and an evaluation on **real bank-transaction data of 223 university students** from the public
SAVINGS Trial (TQ3; Mendeley Data, doi:10.17632/3knnrb8x6d.1, CC BY 4.0, file in `data/real/`).
The synthetic profiles are kept only as a stress-test workload.

## Reproduce in one command

Python 3.12, from the repository root:

```bash
python -m pip install -r requirements.txt
python run_final.py             # tests, verification, statistics, figures (~1 min)
python run_final.py --measure   # additionally re-runs the 5-session benchmark on your machine
```

Conda: `conda env create -f environment.yml && conda activate saving-research-task3`.
No GPU, API key or network access is needed. The real data file is included in `data/real/`.

## Results (final paper)

| Question | Result | Files |
|---|---|---|
| TQ1 correctness | Both timelines match a month-by-month reference: 330/330 profiles, 97/97 boundary cases. Branches of Eq. (3): 244 during installments, 44 after, 42 infeasible (warning). | `data/processed/calculator_verification.json` |
| TQ2 cost | One profile: median 16.3 µs (95% CI upper 25 µs), requirement < 1 ms met. Marginal cost 1.27 µs/profile + 23 µs overhead. Same-task MonthSim needs 0.54× the calculator's time: validation and output construction dominate. 0 errors in 7,500 batches. | `data/processed/final_benchmark_*.csv`, `data/raw/final/` |
| TQ3 real data | 223 students (Warwick UK, Monash AU): median money in £953/month, out £991, surplus −£6. A £1000 goal is feasible for 41% saving only and 12% with a 4×£150 purchase (median delay 2 months); 88% get the affordability warning. ±10% income → 18% / 75% feasible. 0 mismatches vs the month-by-month reference; 1.3 µs per real profile. | `src/real_data_eval.py`, `data/processed/real_results.json`, `data/processed/real_profiles.csv` |

![Latency](reports/figures/final_latency_vs_load.png)
Real-data figure: `paper/figures/real_data.pdf`.

The earlier LLM-persona pre-test is archived in `data/llm_personas/` but is no longer part of the paper.

## Layout

| Path | Purpose |
|---|---|
| `paper/P821_final.pdf` | **Final paper (PDF)**; source `paper/main.tex` + `paper/figures/` (Overleaf, pdflatex or tectonic) |
| `src/mentor_preview.py` | The calculator (`plan_preview`) |
| `src/verify_calculator.py` | Independent reference simulation, boundary grid, branch counts |
| `src/final_benchmark.py` | 5-session benchmark: Baseline / Proposed / MonthSim, loads 1–10,000 |
| `src/final_analysis.py` | Hierarchical bootstrap, paired contrasts, a + b·n fit, archived persona contrasts, figures |
| `scripts/build_llm_personas.py` | Builds the 120 persona profiles and A/B/C cards |
| `scripts/collect_llm_personas.py` | Merges and checks the raw persona answers |
| `data/llm_personas/` | Inputs, raw answers per session, merged CSV |
| `docs/llm_persona_protocol.md` | Archive only: earlier LLM-persona pre-test, not part of the final paper |
| `docs/response_to_reviewers.md` | Every reviewer comment and how it was addressed |
| `scripts/generate_dataset.py`, `data/synthetic/` | The 330 synthetic profiles (seeds 3242–3245) |
| `run_task3.py`, `src/task3_*.py`, `reports/task3_report.md` | Task 3/4 single-session benchmark, kept for provenance (note: `run_task3.py` regenerates the old README) |

## Provenance

The benchmark ran on 2026-12-15 on an Intel Core i5-13420H laptop (15.7 GB RAM, Windows 11 build 26100,
High performance plan, CPython 3.12.10) at commit `d901d04`; each session's metadata is in
`data/raw/final/session_*_meta.json`. Real data: SAVINGS Trial, Mendeley Data, doi:10.17632/3knnrb8x6d.1 (CC BY 4.0).

## Limitations

The real budgets are UK and Australian students (2017–18), not Almaty; transfers between own accounts, loans and
tuition cannot be separated in the anonymised data. Synthetic budgets are design assumptions used only as a stress
test. The effect of the calculator on decisions has not been tested with people. Timing is from one laptop.

## AI use

Claude (Anthropic) assisted with code, data search and documentation; ChatGPT assisted in earlier
tasks. The authors checked the results and are responsible for the conclusions.

[MIT license](LICENSE). The real data are anonymised by their authors; no names or account numbers are included.
