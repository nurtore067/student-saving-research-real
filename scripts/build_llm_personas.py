"""Build persona cards for the LLM-simulated respondent study (final exam).

Selects 40 profiles per A/B/C group from the 330 synthetic financial profiles
(seed 3246), writes for each persona a pre-exposure profile file and a separate
stimulus card, and groups personas into single-condition batches so that one
simulated respondent session never sees another condition.

Only financial/situational inputs are passed to the model. The rule-generated
responses in the source CSV (pre/post scores, reactions) are never shown.

Run: python scripts/build_llm_personas.py
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SRC = ROOT / 'data/synthetic/synthetic_responses_330.csv'
OUT = ROOT / 'data/llm_personas'
SEED = 3246
PER_GROUP = 40
BATCH_SIZE = 10

LEVEL = {1: 'очень низкий уровень', 2: 'низкий уровень', 3: 'средний уровень', 4: 'высокий уровень', 5: 'очень высокий уровень'}
LITERACY = {0: 'слабо разбираешься в финансах', 1: 'немного разбираешься в финансах',
            2: 'неплохо разбираешься в финансах', 3: 'хорошо разбираешься в финансах'}
HOUSING = dict(parents='с родителями', dorm='в общежитии', shared_rent='в съёмной квартире с соседями',
               relatives='у родственников')
EMPLOY = dict(none='не работаешь', part_time='работаешь неполный день', full_time='работаешь полный день',
              freelance='берёшь отдельные заказы (фриланс)')
BARRIER = dict(competing_goals='несколько целей конкурируют за деньги', impulse_spending='спонтанные покупки',
               no_regular_plan='нет регулярного плана', none='особых препятствий нет',
               not_enough_income='не хватает дохода', unexpected_costs='неожиданные расходы',
               unstable_income='нестабильный доход')
FREQ = {1: 'никогда', 2: 'редко', 3: 'иногда', 4: 'часто', 5: 'каждый месяц'}
TRACK = {1: 'не ведёшь бюджет', 2: 'иногда проверяешь остаток', 3: 'ведёшь примерный бюджет',
         4: 'записываешь большинство расходов', 5: 'регулярно планируешь расходы'}
GENERIC = ('Сопоставьте стоимость покупки со своим бюджетом и целью накопления. Проверьте обязательные '
           'расходы и регулярные платежи. Подумайте, останутся ли средства на цель после покупки. Можно '
           'купить товар сейчас, отложить решение или отказаться. Выбирайте подходящий вам вариант.')


def kzt(x) -> str:
    return f'{int(x):,}'.replace(',', ' ') + ' ₸'


def headphones(need: int) -> str:
    # Situation instead of the numeric score, so the model is not handed its own answer.
    if need <= 2:
        return 'У тебя есть хорошие наушники, они работают без проблем.'
    if need <= 5:
        return 'Твои наушники работают, но уже старые и не очень удобные.'
    return 'Твои наушники недавно сломались, сейчас нормальных наушников нет.'


def profile_text(r) -> str:
    return f"""Ты — студент(ка) {int(r.study_year)} курса университета в Алматы, тебе {int(r.age)} лет. Живёшь {HOUSING.get(r.housing, r.housing)}, {EMPLOY.get(r.employment_status, r.employment_status)}.
Кратко о тебе: {r.persona_description_ru.split('.')[0]}.

Деньги за последний месяц:
- доход от работы: {kzt(r.monthly_work_income_kzt)}; стипендия: {kzt(r.monthly_scholarship_kzt)}; помощь семьи: {kzt(r.monthly_family_support_kzt)}; всего {kzt(r.monthly_income_kzt)}{' (доход нестабильный, сильно меняется по месяцам)' if r.income_irregular else ''};
- жильё: {kzt(r.monthly_housing_kzt)}; базовые расходы (еда, транспорт, связь, учёба): {kzt(r.monthly_living_kzt)}; помощь семье: {kzt(r.monthly_family_transfer_kzt)}; платежи по действующим рассрочкам: {kzt(r.monthly_installment_kzt)};
- прочие траты: {kzt(r.monthly_other_spending_kzt)}; отложил(а) в прошлом месяце: {kzt(r.last_month_saved_kzt)}.

Привычки: за полгода откладывал(а) деньги {FREQ[int(r.saving_frequency)]}; {TRACK[int(r.budget_tracking)]}; главное препятствие для накоплений — {BARRIER.get(r.saving_barrier, r.saving_barrier)}.
Характер: самодисциплина — {LEVEL[int(r.persona_discipline)]}, импульсивность — {LEVEL[int(r.persona_impulsivity)]}, оптимизм — {LEVEL[int(r.persona_optimism)]}, внимательность к деталям — {LEVEL[int(r.persona_attention)]}; ты {LITERACY[int(r.persona_literacy)]}. Доверие к цифровым помощникам в финансах — {LEVEL[int(r.digital_coach_trust)]}.

Твоя цель: накопить на {r.goal_label_ru} — {kzt(r.goal_target_kzt)}, уже отложено {kzt(r.current_goal_savings_kzt)}, хочешь успеть за {int(r.goal_horizon_months)} мес.
Наушники: {headphones(int(r.headphone_need))}
"""


def card_text(r, group: str) -> str:
    primary, secondary = (('24 000 ₸ за наушники', '4 платежа по 6 000 ₸') if group == 'A'
                          else ('4 платежа по 6 000 ₸', '24 000 ₸ за наушники'))
    guidance = GENERIC if group in ('A', 'B') else r.guidance_text_ru
    return f"""Представьте, что рассматриваете покупку беспроводных наушников. В этом условном предложении полная стоимость составляет 24 000 ₸. Возможна оплата четырьмя равными ежемесячными платежами по 6 000 ₸. Дополнительных комиссий нет.

КАРТОЧКА ТОВАРА
  [крупно]  {primary}
  [мельче]  {secondary}

Подсказка: {guidance}
"""


def main() -> None:
    df = pd.read_csv(SRC, encoding='utf-8-sig')
    rng = random.Random(SEED)
    chosen = []
    for g in 'ABC':
        ids = sorted(df.loc[df.group == g, 'participant_id'])
        chosen += [(g, pid) for pid in rng.sample(ids, PER_GROUP)]
    by_id = df.set_index('participant_id')
    manifest = []
    for g in 'ABC':
        items = [pid for gg, pid in chosen if gg == g]
        for b in range(0, len(items), BATCH_SIZE):
            batch = f'{g}{b // BATCH_SIZE + 1}'
            d = OUT / 'inputs' / batch
            d.mkdir(parents=True, exist_ok=True)
            for pid in items[b:b + BATCH_SIZE]:
                r = by_id.loc[pid]
                (d / f'{pid}_1_profile.md').write_text(profile_text(r), encoding='utf-8')
                (d / f'{pid}_2_card.md').write_text(card_text(r, g), encoding='utf-8')
                manifest.append(dict(participant_id=pid, group=g, batch=batch,
                                     headphone_need_source=int(r.headphone_need)))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'manifest.json').write_text(json.dumps(dict(seed=SEED, per_group=PER_GROUP, batch_size=BATCH_SIZE,
                                                       personas=manifest), ensure_ascii=False, indent=1),
                                       encoding='utf-8')
    print(f'{len(manifest)} personas in {len({m["batch"] for m in manifest})} batches')


if __name__ == '__main__':
    main()
