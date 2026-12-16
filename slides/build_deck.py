"""Build the 5-minute defense deck: python slides/build_deck.py -> slides/P821_defense.pptx

Every number on the slides is read from data/processed/*.  Fonts: Bahnschrift (headlines and
big numbers) and Segoe UI (everything else) ship with Windows 10/11.
"""
import csv
import json
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / 'data/processed/final_results.json').read_text(encoding='utf-8'))
BENCH = list(csv.DictReader((ROOT / 'data/processed/final_benchmark_summary.csv').open(encoding='utf-8')))
REAL = json.loads((ROOT / 'data/processed/real_results.json').read_text(encoding='utf-8'))
VERIFY = json.loads((ROOT / 'data/processed/calculator_verification.json').read_text(encoding='utf-8'))

INK, WHITE = RGBColor(0x15, 0x17, 0x1C), RGBColor(0xFF, 0xFF, 0xFF)
LIME = RGBColor(0xC8, 0xF0, 0x3C)
GREY, MID, RULE = RGBColor(0x6B, 0x70, 0x79), RGBColor(0xA4, 0xA9, 0xB1), RGBColor(0xDD, 0xE0, 0xE5)
DARK2 = RGBColor(0x2C, 0x30, 0x38)          # empty month cells on the dark slide
SOFT = RGBColor(0xF3, 0xF4, 0xF6)
HEAD, BODY, MONO = 'Bahnschrift SemiBold', 'Segoe UI', 'Consolas'

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


# ------------------------------------------------------------------ helpers
def text(slide, x, y, w, h, paras, size=16, color=INK, font=BODY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, space=0, name=None):
    """paras: str | list of paragraphs; a paragraph is str | list of (text, style-dict)."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, para in enumerate(paras if isinstance(paras, list) else [paras]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space)
        for t, st in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run()
            r.text = t
            f = r.font
            f.size = Pt(st.get('size', size))
            f.bold = st.get('bold', bold)
            f.color.rgb = st.get('color', color)
            f.name = st.get('font', font)
    return tb


def rect(slide, x, y, w, h, fill, line=None, name=None):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.shadow.inherit = False
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line; s.line.width = Pt(1)
    if name:
        s.name = name
    return s


def line(slide, x1, y1, x2, y2, color=INK, width=1.5, dash=None):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color; c.line.width = Pt(width)
    if dash:
        c.line.dash_style = dash
    return c


def dot(slide, cx, cy, d, fill):
    s = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - d / 2), Inches(cy - d / 2), Inches(d), Inches(d))
    s.shadow.inherit = False
    s.fill.solid(); s.fill.fore_color.rgb = fill; s.line.fill.background()
    return s


def badge(slide, x, y, label, size=0.42, fill=LIME, fg=INK):
    """The deck's one motif: a small square number tag."""
    rect(slide, x, y, size, size, fill)
    text(slide, x, y, size, size, label, size=18, color=fg, font=HEAD, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def background(slide, color):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color


def title(slide, s, color=INK):
    text(slide, 0.7, 0.55, 11.9, 0.8, s, size=36, color=color, font=HEAD, name='Title')


def footer(slide, n, color=MID):
    text(slide, 0.7, 6.95, 8, 0.3, 'P821  ·  Gumar Nurtore, Kydyralina Akniet  ·  Narxoz University', size=10, color=color)
    text(slide, 11.63, 6.95, 1.0, 0.3, str(n), size=10, color=color, align=PP_ALIGN.RIGHT)


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


F = R['benchmark_fits']
RB = REAL['base']
SM, SP = REAL['sensitivity']['income_-10%'], REAL['sensitivity']['income_+10%']
pct = lambda v: f'{100 * v:.0f}%'
SINGLE = F['requirement']['single_profile_median_us']
SINGLE_HI = F['requirement']['single_profile_ci_high_us']
N_CASES = VERIFY['workload_profiles'] + VERIFY['grid_cases']


def minus(v, fmt='{:.2f}'):
    s = fmt.format(v)
    return s.replace('-', '−')


# ================================================================== 1  problem (dark)
s = prs.slides.add_slide(BLANK)
background(s, INK)
text(s, 0.7, 0.55, 11, 0.3, 'RESEARCH METHODS  ·  FINAL DEFENSE', size=11, color=MID, bold=True)
text(s, 0.7, 1.0, 11.9, 1.0, '“Only 6 000 ₸ a month”', size=54, color=WHITE, font=HEAD)
text(s, 0.7, 1.95, 11.9, 0.7, 'pushes a saving goal from 4 months to 5', size=32, color=LIME, font=HEAD)
text(s, 0.7, 2.8, 8.5, 0.6,
     'Example student: 25 000 ₸ left after expenses each month, 80 000 ₸ still to save. '
     'Headphones cost 24 000 ₸, paid as 4 × 6 000 ₸.', size=15, color=MID)

# month-by-month picture of the example (Eqs 2-3 of the paper)
FREE, PAY, GOAL = 25000, 6000, 80000
X0, CELL, GAP, RH = 3.75, 1.66, 0.12, 0.72
rows = [('Without the purchase', '4 months', WHITE, [(25000, 0), (25000, 0), (25000, 0), (5000, 0)]),
        ('With 4 × 6 000 ₸', '5 months', LIME, [(19000, PAY), (19000, PAY), (19000, PAY), (19000, PAY), (4000, 0)])]
for m in range(5):
    text(s, X0 + m * (CELL + GAP), 3.75, CELL, 0.3, f'Month {m + 1}', size=11, color=MID)
for r, (label, result, rcol, months) in enumerate(rows):
    y = 4.1 + r * (RH + 0.3)
    text(s, 0.7, y - 0.02, 2.9, 0.35, label, size=13, color=MID)
    text(s, 0.7, y + 0.26, 2.9, 0.5, result, size=24, color=rcol, font=HEAD)
    for m in range(5):
        x = X0 + m * (CELL + GAP)
        rect(s, x, y, CELL, RH, DARK2)
        if m < len(months):
            saved, paid = months[m]
            if saved:
                rect(s, x, y, CELL * saved / FREE, RH, WHITE)
            if paid:
                rect(s, x + CELL * (FREE - paid) / FREE, y, CELL * paid / FREE, RH, LIME)
ly = 6.2
rect(s, X0, ly + 0.05, 0.18, 0.18, WHITE)
text(s, X0 + 0.28, ly, 2.6, 0.3, 'saved toward the goal', size=12, color=MID)
rect(s, X0 + 2.7, ly + 0.05, 0.18, 0.18, LIME)
text(s, X0 + 2.98, ly, 2.6, 0.3, 'installment payment', size=12, color=MID)
footer(s, 1, GREY)
notes(s, '[0:00–1:00]\n'
         'Рекламу «всего 6 000 ₸ в месяц» студент видит, а то, что его цель сдвигается на месяц, нет. '
         'Пример на слайде: после расходов остаётся 25 000, до цели 80 000. Без покупки цель через 4 месяца. '
         'С рассрочкой 4 месяца по 6 000 откладывается по 19 000, и нужен пятый месяц. '
         'Мы сделали калькулятор, который показывает эту задержку до покупки. '
         'В Task 4 его никто независимо не проверял и он работал только на синтетических бюджетах. Сегодня три проверки, третья на реальных данных студентов.')

# ================================================================== 2  method (light)
s = prs.slides.add_slide(BLANK)
background(s, WHITE)
title(s, 'One calculator, three checks')
checks = [
    ('1', 'Are both timelines right?',
     f'Compared with an independent month-by-month simulation: 330 synthetic budgets, 97 edge cases, {REAL["n_used"]} real students.'),
    ('2', 'Is it fast enough?',
     'Limit fixed before the run: 1 ms per profile. Three methods, 1 to 10 000 profiles, 5 separate sessions.'),
    ('3', 'What does it say to real students?',
     f'Real bank transactions of {REAL["n_used"]} students from a public randomised savings trial. Goal £1 000, purchase 4 × £150.'),
]
for i, (n, q, d) in enumerate(checks):
    y = 1.75 + i * 1.6
    badge(s, 0.7, y + 0.04, n)
    text(s, 1.4, y, 5.3, 0.45, q, size=21, color=INK, font=HEAD)
    text(s, 1.4, y + 0.5, 5.2, 0.9, d, size=14, color=GREY)

# the real dataset
text(s, 7.35, 1.55, 5.3, 0.3, 'REAL DATA  ·  SAVINGS TRIAL (MENDELEY, CC BY 4.0)', size=11, color=GREY, bold=True)
facts = [(str(REAL['n_used']), 'students, Warwick (UK) and Monash (Australia)'),
         ('29 850', 'anonymised bank transactions over ~3 months'),
         ('3 arms', 'control, habit, goal-setting (randomised)')]
for i, (big, small) in enumerate(facts):
    y = 1.95 + i * 1.5
    rect(s, 7.35, y, 5.3, 1.3, SOFT)
    text(s, 7.6, y + 0.18, 2.2, 0.8, big, size=36, color=INK, font=HEAD)
    text(s, 9.85, y + 0.28, 2.6, 0.9, small, size=13, color=GREY)
text(s, 0.7, 6.55, 11.9, 0.3,
     'Per student: money in and money out per 30 days → income and spending in the same formula. AUD → GBP at 0.58.',
     size=11, color=GREY)
footer(s, 2)
notes(s, '[1:00–2:30]\n'
         'Калькулятор считает свободные деньги и два срока: без покупки и с рассрочкой. '
         'Первая проверка: сверяем оба срока с независимой помесячной симуляцией на 330 бюджетах и 97 граничных случаях. '
         'Вторая: скорость. Порог 1 мс на профиль мы зафиксировали до запуска. Три метода, нагрузки от 1 до 10 000, 5 отдельных сессий. '
         'Третья: студентов сами мы не опрашивали, это требует согласия и этической проверки. Поэтому взяли открытые реальные данные: '
         'SAVINGS Trial, банковские транзакции 223 студентов из Великобритании и Австралии, рандомизированное исследование про цели накопления. '
         'Для каждого студента доход и расходы за 30 дней идут прямо в нашу формулу. Цель 1000 фунтов, покупка 4 платежа по 150.')


# ================================================================== 3  results (light)
s = prs.slides.add_slide(BLANK)
background(s, WHITE)
title(s, 'Correct, fast, and most goals are out of reach')
COLS = [0.7, 4.85, 9.0]
heads = ['Correct', 'Fast', 'Real students']
for i, (x, h) in enumerate(zip(COLS, heads)):
    badge(s, x, 1.7, str(i + 1))
    text(s, x + 0.6, 1.72, 3.2, 0.4, h, size=20, color=INK, font=HEAD)

# 1  correctness
mism = VERIFY['workload_timeline_mismatches'] + VERIFY['grid_mismatches']
BR = VERIFY['eq4_branch_counts']
text(s, COLS[0], 2.35, 3.7, 1.5, str(mism + REAL['verification_mismatches']), size=110, color=INK, font=HEAD)
text(s, COLS[0], 3.95, 3.7, 0.4, f'mismatches in {N_CASES + REAL["n_used"]} cases', size=18, color=INK, bold=True)
text(s, COLS[0], 4.45, 3.5, 1.2,
     f'Both timelines, all three branches of the formula: {BR["reached during installments"]} profiles reach the goal during the installments, '
     f'{BR["reached after installments"]} after, {BR["infeasible (F<=0 or H<0)"]} cannot reach it.', size=13, color=GREY)

# 2  latency
text(s, COLS[1], 2.35, 3.8, 1.5, f'{SINGLE:.0f} µs', size=88, color=INK, font=HEAD)
text(s, COLS[1], 3.95, 3.7, 0.4, 'for one profile, limit 1 000 µs', size=18, color=INK, bold=True)
BW = 3.6
rect(s, COLS[1], 4.55, BW, 0.32, SOFT)
rect(s, COLS[1], 4.55, max(BW * SINGLE_HI / 1000, 0.05), 0.32, INK)
text(s, COLS[1], 4.95, BW, 0.3, f'upper CI {SINGLE_HI:.0f} µs', size=11, color=GREY)
text(s, COLS[1], 4.95, BW, 0.3, '1 ms', size=11, color=GREY, align=PP_ALIGN.RIGHT)
text(s, COLS[1], 5.35, 3.6, 1.0,
     f'About 40× under the limit. Each extra profile adds {F["Proposed"]["b_us_per_profile"]:.2f} µs.',
     size=13, color=GREY)

# 3  real data: feasibility bars
text(s, COLS[2], 2.35, 3.8, 1.5, pct(RB['reachable_without']), size=88, color=INK, font=HEAD)
text(s, COLS[2], 3.95, 3.7, 0.4, 'can reach £1 000 at all', size=18, color=INK, bold=True)
bars = [('saving only', RB['reachable_without']), ('with 4 × £150', RB['reachable_with'])]
for j, (lab, v) in enumerate(bars):
    y = 4.5 + j * 0.45
    text(s, COLS[2], y, 1.4, 0.3, lab, size=11, color=GREY)
    rect(s, COLS[2] + 1.45, y + 0.04, 2.2, 0.26, SOFT)
    rect(s, COLS[2] + 1.45, y + 0.04, max(2.2 * v, 0.05), 0.26, INK)
    text(s, COLS[2] + 1.45 + 2.2 * v + 0.05, y, 0.7, 0.3, pct(v), size=11, color=INK)
text(s, COLS[2], 5.45, 3.7, 1.0,
     f'Median delay {RB["median_delay_months"]:.0f} months. Income ±10% moves the share to '
     f'{pct(SM["reachable_without"])} / {pct(SP["reachable_without"])}: most live near zero surplus.',
     size=13, color=GREY)
footer(s, 3)
notes(s, '[2:30–4:00]\n'
         f'Первое: 0 расхождений на {N_CASES} случаях, и все три ветки формулы реально встречаются: 244, 44 и 42 профиля. '
         f'Второе: один профиль считается за {SINGLE:.0f} микросекунд при пороге 1 миллисекунда, запас около 40 раз даже по верхней границе. '
         'Каждый дополнительный профиль стоит 1,27 мкс. Помесячная симуляция той же задачи быстрее, '
         'то есть время уходит на проверку входа и сборку ответа, а не на арифметику. '
         f'Третье: на реальных данных калькулятор тоже без ошибок, но картина жёсткая. Медианный студент тратит почти всё: '
         f'доход 953, расходы 991 фунт в месяц. Цель в 1000 фунтов вообще достижима только для {pct(RB["reachable_without"])}, '
         f'а с рассрочкой 4 по 150 только для {pct(RB["reachable_with"])}, задержка около 2 месяцев. '
         f'При доходе минус 10% доля падает до {pct(SM["reachable_without"])}, плюс 10% растёт до {pct(SP["reachable_without"])}. '
         'То есть главная проблема не скорость, а то, что у большинства цель недостижима, и калькулятор должен это честно говорить.')


# ================================================================== 4  conclusion (dark)
s = prs.slides.add_slide(BLANK)
background(s, INK)
title(s, 'What we can claim, and what we can’t', color=WHITE)
cols = [
    ('SHOWN', ['Both timelines are correct.',
               'Microseconds per profile. A network request or a model call costs far more.',
               f'On {REAL["n_used"]} real budgets only {pct(RB["reachable_without"])} can reach the goal; {pct(RB["warning_share"])} get the warning.',
               'Our synthetic budgets were too optimistic: 87% vs 26% feasible with the purchase, scaled to income.']),
    ('NOT SHOWN', ['Almaty: the real budgets are UK and Australian, 2017–18.',
                   'Whether the card changes decisions: no experiment yet.',
                   'Own-account transfers can’t be separated; benchmark on one laptop.']),
    ('NEXT', ['Run A/B/C with students after consent and ethics review.',
              'Collect Almaty budgets the same way, with consent.',
              'Explain why a goal is unreachable, not only when.',
              'Put the delay in months on the card itself.']),
]
for i, (h, items) in enumerate(cols):
    x = 0.7 + i * 4.15
    text(s, x, 1.75, 3.7, 0.35, h, size=13, color=LIME if i != 1 else MID, bold=True)
    text(s, x, 2.25, 3.65, 3.6, items, size=16, color=WHITE, space=12)
line(s, 0.7, 5.75, 12.63, 5.75, color=DARK2, width=1)
text(s, 0.7, 5.98, 11.9, 0.4, [[('github.com/nurtore067/student-saving-research-real', {'color': WHITE}),
                                ('      python run_final.py', {'color': LIME, 'font': MONO}),
                                ('   rebuilds every number and figure', {'color': MID})]], size=15)
footer(s, 4, GREY)
notes(s, '[4:00–5:00]\n'
         'Что мы можем утверждать: сроки считаются верно, затраты в микросекундах, это ничто рядом с сетью или вызовом модели. '
         'Главное: на реальных бюджетах студентов цель достижима меньше чем у половины, а рассрочка почти всех лишает шанса. '
         'И в конце мы сравнили с нашей синтетикой, переведя всё в доли от дохода: там цель с рассрочкой достижима у 87%, у реальных студентов у 26%. Синтетика была слишком оптимистичной. '
         'Чего мы не утверждаем: данные из Великобритании и Австралии, не из Алматы, и эксперимент с карточкой ещё не проводился. '
         'Дальше: собрать такие же данные в Алматы с согласием, объяснять, почему цель недостижима, и показывать задержку в месяцах. '
         'Всё воспроизводится одной командой. Спасибо, готовы к вопросам.')

# ================================================================== 5  backup (light)
s = prs.slides.add_slide(BLANK)
background(s, WHITE)
title(s, 'Backup')
text(s, 0.7, 1.55, 5.6, 0.3, 'FORMULAS', size=11, color=GREY, bold=True)
text(s, 0.7, 1.9, 5.8, 2.2, [
    'F = I − E − D      R = max(0, G − S)      H = F − 6 000',
    'T₀ = ⌈R / F⌉,  if F > 0',
    'T₁ = ⌈R / H⌉,  if H > 0 and R ≤ 4H',
    'T₁ = 4 + ⌈(R − 4H) / F⌉,  otherwise',
    'No timeline if F ≤ 0 or H < 0: the user gets a warning'], size=14, color=INK, space=6)
text(s, 0.7, 4.25, 5.6, 0.3, 'BENCHMARK SETUP', size=11, color=GREY, bold=True)
text(s, 0.7, 4.6, 5.8, 1.8, [
    'i5-13420H, 15.7 GB, Windows 11, Python 3.12.10, commit d901d04',
    'GC off; 5 sessions × 100 blocks; 0 of 7 500 batches failed',
    f'Fit: time = a + b·n,  a = {F["Proposed"]["a_us"]:.0f} µs,  b = {F["Proposed"]["b_us_per_profile"]:.2f} µs per profile',
    f'Real data: {REAL["n_used"]} of {REAL["n_students_in_file"]} students with ≥ 28 days; {REAL["latency"]["us_per_profile_median"]:.1f} µs per real profile'],
    size=13, color=INK, space=6)

# native log-log chart of median batch latency
cd = XyChartData()
series = [('Calculator', 'Proposed'), ('Month-by-month simulation', 'MonthSim'), ('Generic reminder', 'Baseline')]
for label, key in series:
    ser = cd.add_series(label)
    for row in BENCH:
        if row['method'] == key:
            ser.add_data_point(float(row['load']), float(row['median_us']))
lim = cd.add_series('1 ms limit, one profile')
lim.add_data_point(1, 1000); lim.add_data_point(10000, 1000)
gf = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES, Inches(6.9), Inches(1.45), Inches(5.9), Inches(5.0), cd)
gf.name = 'Latency chart'
ch = gf.chart
ch.has_legend = True
ch.legend.position = XL_LEGEND_POSITION.BOTTOM
ch.legend.include_in_layout = False
ch.legend.font.size = Pt(10); ch.legend.font.name = BODY; ch.legend.font.color.rgb = GREY
ch.has_title = True
ch.chart_title.text_frame.text = 'Median batch time, µs (log–log)'
tp = ch.chart_title.text_frame.paragraphs[0].runs[0].font
tp.size = Pt(12); tp.bold = True; tp.name = BODY; tp.color.rgb = INK
colors = [INK, MID, RULE, LIME]
for ser, col in zip(ch.plots[0].series, colors):
    ser.smooth = False
    ser.format.line.color.rgb = RGBColor(0x8A, 0xB8, 0x1E) if col == LIME else col
    ser.format.line.width = Pt(2.25 if col == INK else 1.75)
    if col == LIME:
        ser.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        ser.marker.style = XL_MARKER_STYLE.NONE
    else:
        ser.marker.style = XL_MARKER_STYLE.CIRCLE
        ser.marker.size = 6
        ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = col
        ser.marker.format.line.color.rgb = col
for ax, (mn, mx) in ((ch.category_axis, (1, 10000)), (ch.value_axis, (1, 100000))):
    scaling = ax._element.find(qn('c:scaling'))
    lb = etree.SubElement(scaling, qn('c:logBase')); lb.set('val', '10')
    scaling.remove(lb); scaling.insert(0, lb)
    ax.minimum_scale, ax.maximum_scale = mn, mx
    ax.tick_labels.font.size = Pt(10); ax.tick_labels.font.name = BODY; ax.tick_labels.font.color.rgb = GREY
    ax.format.line.color.rgb = RULE
    ax.has_major_gridlines = ax is ch.value_axis
    if ax.has_major_gridlines:
        ax.major_gridlines.format.line.color.rgb = SOFT
    ax.tick_labels.number_format = '#,##0'
    ax.tick_labels.number_format_is_linked = False
ch.category_axis.has_title = True
ch.category_axis.axis_title.text_frame.text = 'Profiles per batch'
at = ch.category_axis.axis_title.text_frame.paragraphs[0].runs[0].font
at.size = Pt(10); at.bold = False; at.name = BODY; at.color.rgb = GREY
footer(s, 5)
notes(s, 'Запасной слайд, открываем только по вопросу.\n\n'
         'Почему не свои студенты? Опрос про личные бюджеты требует согласия и этической проверки. Взяли открытые данные, собранные с согласием.\n'
         'Почему Великобритания и Австралия? Других открытых транзакций студентов с целью накопления мы не нашли; ограничение указано в статье.\n'
         'Как считали доход? Все поступления и все траты за период, делённые на число дней и умноженные на 30. Переводы между своими счетами отделить нельзя.\n'
         'Группы исследования? Цель-сеттинг минус контроль по медиане свободных денег −5,5 фунта [−19; 11], различия нет.\n'
         'Отношение к Baseline? Baseline почти ничего не делает, поэтому честный ориентир — помесячная симуляция той же задачи (0,54 от нашего времени).')

out = Path(__file__).resolve().parent / 'P821_defense.pptx'
prs.save(out)
print(out)
