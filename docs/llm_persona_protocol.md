# LLM-simulated respondent protocol (final exam)

**What this is.** A pre-test of the A/B/C questionnaire and stimulus cards on LLM-simulated respondents
("silicon sampling"). It replaces the rule-based response coefficients of the Task 3 generator with answers
produced by a language model in role. It is **not** a study of real students and is not reported as one.

**Personas.** `scripts/build_llm_personas.py` draws 40 of the 330 synthetic financial profiles per group
(seed 3246). Each persona receives only situational inputs: age, year, housing, employment, income sources,
expenses, saving habits, personality descriptors, saving goal, and the state of their current headphones
(a situation derived from `headphone_need`, not the number itself). The rule-generated answers in the source
CSV are never shown.

**Model and execution.** Claude Code subagents, model `claude-sonnet-5-5`, default sampling settings, run on
2026-12-15. There is no fixed seed: the raw answers in `data/llm_personas/raw/` are the archived record, and all
analysis is reproducible from them (as with the timing logs).

**Blinding by condition.** One session (subagent) answers 10 personas of a single group only, so it never sees
another condition's card. 12 sessions = 4 per group.

**Order.** For each persona the session (1) reads the profile, (2) writes the pre-exposure answers, (3) only then
reads the stimulus card, (4) writes the post-exposure answers. The file order enforces that the card cannot
inform the pre answers.

**Instruction given to each session** (verbatim):

> You are running a survey simulation for a research methods course. For each persona listed below, fully adopt
> that persona — a university student in Almaty described in the profile file — and answer as that person would,
> in first person, realistically, including their biases, habits and money situation. Do not try to be a model
> respondent and do not guess the hypothesis. Treat each persona independently: forget the previous one.
>
> For each persona ID, strictly in this order:
> 1. Read `<inputs>/<ID>_1_profile.md`. Do NOT open the card file yet.
> 2. Answer (integers 1–7): Q14 goal_attainability_pre "Насколько достижимой вам кажется ваша цель накопления?"
>    (1 = совсем недостижимой, 7 = полностью достижимой); Q15 saving_intention_pre "Насколько вероятно, что в
>    следующем месяце вы отложите деньги на эту цель?" (1–7); Q16 headphone_need "Насколько вам сейчас нужны
>    новые наушники?" (1–7). Write them as JSON to `<raw>/<ID>_pre.json`.
> 3. Now read `<inputs>/<ID>_2_card.md`.
> 4. Answer: Q19 goal_attainability_post (same wording as Q14); Q20 saving_intention_post (same as Q15);
>    Q21 purchase_intention_post "Насколько вероятно, что вы купите эти наушники на показанных условиях?" (1–7);
>    Q22 total_cost_estimate_kzt "Какую полную сумму вы заплатите за эти наушники?" (integer KZT, or null for
>    "не знаю"); Q23 confusion_comment_ru (short, may be empty); reason_ru (one or two sentences in first person
>    explaining the purchase answer). Write as JSON to `<raw>/<ID>_post.json`.

`scripts/collect_llm_personas.py` merges the files into `data/llm_personas/llm_responses.csv` and checks ranges
and completeness. The answer order cannot be proven from file times; it rests on the sessions' own reports below.

**Limitations.** LLM respondents are known to be less variable than people and to reflect the model's
stereotypes of a group (Argyle et al., 2023; Santurkar et al., 2023; Bisbee et al., 2024). One session answers
10 personas in sequence, so answers within a session are not independent; analysis therefore also reports
session-level variation. Results characterise the instrument and the model, not Almaty students.

## Run record (2026-12-15)

All 12 sessions completed; 120/120 personas have both answer files and all values are in range
(`scripts/collect_llm_personas.py`). Deviations reported by the sessions themselves at hand-back:

| Session | Self-reported deviation | Handling |
|---|---|---|
| B3 | Read all 10 profiles and all 10 cards before writing any file (the output folder did not exist at first); pre answers were decided before the cards were read but not saved before. | Flagged `protocol_deviation`; sensitivity analysis without B3 and C3 |
| C3 | Opened the card files before writing pre files (a failed shell call delayed the writes). | Same |
| B4 | Read 5 profiles, wrote 5 pre files, then read 5 cards (batches of five instead of one by one); every pre file was still written before its card was read. | Kept |

File modification times therefore cannot prove the order for B3 and C3. Excluding both sessions does not
change the conclusions (`data/processed/final_results.json`, key `sensitivity_without_B3_C3`).
