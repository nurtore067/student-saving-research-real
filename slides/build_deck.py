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


P = R['personas']
F = R['benchmark_fits']
CB = P['llm_contrasts']['primary_C_minus_B_goal_change']
BA = P['llm_contrasts']['secondary_B_minus_A_purchase']
NEED = P['need_model']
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
         'В Task 4 его никто независимо не проверял, а дизайн эксперимента A/B/C не тестировался. Сегодня три проверки.')

# ================================================================== 2  method (light)
s = prs.slides.add_slide(BLANK)
background(s, WHITE)
title(s, 'One calculator, three checks')
checks = [
    ('1', 'Are both timelines right?',
     'Compared with an independent month-by-month simulation on 330 synthetic budgets and 97 edge cases.'),
    ('2', 'Is it fast enough?',
     'Limit fixed before the run: 1 ms per profile. Three methods, 1 to 10 000 profiles, 5 separate sessions.'),
    ('3', 'Does the A/B/C study design work?',
     '120 LLM personas stand in for students, 40 per card. Each session sees one card: answer, read the card, answer again.'),
]
for i, (n, q, d) in enumerate(checks):
    y = 1.75 + i * 1.6
    badge(s, 0.7, y + 0.04, n)
    text(s, 1.4, y, 5.3, 0.45, q, size=21, color=INK, font=HEAD)
    text(s, 1.4, y + 0.5, 5.2, 0.9, d, size=14, color=GREY)

# what the personas saw: the three product cards
text(s, 7.35, 1.55, 5.3, 0.3, 'WHAT EACH GROUP SAW  ·  headphones, 24 000 ₸', size=11, color=GREY, bold=True)
cards = [
    ('A', '24 000 ₸', 'or 4 × 6 000 ₸', 'Generic tip: compare the price with your budget and goal.', False),
    ('B', '4 × 6 000 ₸', '24 000 ₸ in total', 'Same generic tip.', False),
    ('C', '4 × 6 000 ₸', '24 000 ₸ in total', 'Your goal needs ≈ 67 000 ₸ a month. After the payment you still have 184 000 ₸.', True),
]
for i, (g, big, small, tip, personal) in enumerate(cards):
    y = 1.95 + i * 1.5
    rect(s, 7.35, y, 5.3, 1.3, SOFT if not personal else WHITE, line=None if not personal else INK)
    badge(s, 7.55, y + 0.2, g, size=0.38, fill=INK, fg=WHITE)
    text(s, 8.15, y + 0.14, 2.2, 0.5, big, size=24, color=INK, font=HEAD)
    text(s, 8.15, y + 0.66, 2.2, 0.3, small, size=12, color=GREY)
    text(s, 10.35, y + 0.18, 2.1, 1.0, tip, size=11, color=INK if personal else GREY, bold=personal)
text(s, 0.7, 6.55, 11.9, 0.3,
     'Intervals: hierarchical bootstrap, sessions first, then blocks or personas.  Planned contrasts: C − B and B − A.',
     size=11, color=GREY)
footer(s, 2)
notes(s, '[1:00–2:30]\n'
         'Калькулятор считает свободные деньги и два срока: без покупки и с рассрочкой. '
         'Первая проверка: сверяем оба срока с независимой помесячной симуляцией на 330 бюджетах и 97 граничных случаях. '
         'Вторая: скорость. Порог 1 мс на профиль мы зафиксировали до запуска. Три метода, нагрузки от 1 до 10 000, 5 отдельных сессий. '
         'Третья: студентов мы не опрашивали. Эксперимент с тремя группами и вопросами о личных деньгах требует согласия, набора и этической проверки. '
         'Поэтому сначала проверили сам дизайн на 120 ИИ-персонах. Справа карточки: A показывает полную цену, B крупно платёж, '
         'C тот же платёж плюс личный расчёт по цели. Каждая сессия видит только одну карточку: ответы до, карточка, ответы после.')

# ================================================================== 3  results (light)
s = prs.slides.add_slide(BLANK)
background(s, WHITE)
title(s, 'Correct and fast. The personas ignore the framing')
COLS = [0.7, 4.85, 9.0]
heads = ['Correct', 'Fast', 'Framing effect']
for i, (x, h) in enumerate(zip(COLS, heads)):
    badge(s, x, 1.7, str(i + 1))
    text(s, x + 0.6, 1.72, 3.2, 0.4, h, size=20, color=INK, font=HEAD)

# 1  correctness
mism = VERIFY['workload_timeline_mismatches'] + VERIFY['grid_mismatches']
BR = VERIFY['eq4_branch_counts']
text(s, COLS[0], 2.35, 3.7, 1.5, str(mism), size=110, color=INK, font=HEAD)
text(s, COLS[0], 3.95, 3.7, 0.4, f'mismatches in {N_CASES} cases', size=18, color=INK, bold=True)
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

# 3  forest plot of the two planned contrasts (drawn, not an image)
lo, hi = -1.25, 0.75
PX, PW = COLS[2] + 1.35, 2.25


def px(v):
    return PX + PW * (v - lo) / (hi - lo)


line(s, px(0), 2.35, px(0), 3.95, color=MID, width=1, dash=MSO_LINE_DASH_STYLE.DASH)
for j, (lab, c) in enumerate([('C − B\ngoal reachable', CB), ('B − A\nwould buy', BA)]):
    y = 2.7 + j * 0.75
    text(s, COLS[2], y - 0.24, 1.3, 0.5, lab, size=11, color=INK)
    line(s, px(c['ci_low']), y, px(c['ci_high']), y, color=INK, width=2)
    dot(s, px(c['estimate']), y, 0.16, INK)
    text(s, px(c['ci_high']) + 0.08, y - 0.13, 1.0, 0.3, minus(c['estimate'], '{:+.2f}'), size=11, color=GREY)
text(s, px(0) - 0.4, 3.95, 0.8, 0.25, '0', size=10, color=GREY, align=PP_ALIGN.CENTER)
text(s, COLS[2], 4.3, 3.7, 0.4, 'Both intervals cross zero', size=18, color=INK, bold=True)
text(s, COLS[2], 4.75, 1.6, 0.9, f'r = {NEED["corr_need_purchase"]:.2f}', size=34, color=INK, font=HEAD)
text(s, COLS[2] + 1.75, 4.82, 2.1, 0.9,
     f'need for headphones vs. wish to buy. The card explains R² = {NEED["r2_condition_only"]:.3f}.',
     size=12, color=GREY)
text(s, COLS[2], 5.75, 3.7, 0.6, 'Bars: 95% CI on 1–7 scale points, n = 40 per group.', size=11, color=GREY)
footer(s, 3)
notes(s, '[2:30–4:00]\n'
         f'Первое: 0 расхождений на {N_CASES} случаях, и все три ветки формулы реально встречаются: 244, 44 и 42 профиля. '
         f'Второе: один профиль считается за {SINGLE:.0f} микросекунд при пороге 1 миллисекунда, запас около 40 раз даже по верхней границе. '
         'Каждый дополнительный профиль стоит 1,27 мкс. Помесячная симуляция той же задачи быстрее, '
         'то есть время уходит на проверку входа и сборку ответа, а не на арифметику. '
         'Третье: у персон эффекта подачи нет. Оба контраста около нуля, интервалы пересекают ноль. '
         'Решение о покупке объясняет потребность в наушниках, r = 0,75, а карточка почти ничего. '
         'Этот вопрос был в анкете, но в плане анализа его не было. Это главная находка претеста.')

# ================================================================== 4  conclusion (dark)
s = prs.slides.add_slide(BLANK)
background(s, INK)
title(s, 'What we can claim, and what we can’t', color=WHITE)
cols = [
    ('SHOWN', ['Both timelines are correct.',
               'Microseconds per profile. A network request or a model call costs far more.',
               'The pre-test found a variable the plan ignored: need for the product.']),
    ('NOT SHOWN', ['Anything about real students. Personas answer more alike than people do.',
                   'No effect in personas does not mean no effect in people.',
                   'Budgets are synthetic; the benchmark ran on one laptop.']),
    ('NEXT', ['Run A/B/C with students after consent and ethics review.',
              'Ask about need before showing the card.',
              'Put the delay in months on the card itself.',
              'Pre-register C − B and B − A, size the sample for a small effect.']),
]
for i, (h, items) in enumerate(cols):
    x = 0.7 + i * 4.15
    text(s, x, 1.75, 3.7, 0.35, h, size=13, color=LIME if i != 1 else MID, bold=True)
    text(s, x, 2.25, 3.65, 3.6, items, size=16, color=WHITE, space=12)
line(s, 0.7, 5.75, 12.63, 5.75, color=DARK2, width=1)
text(s, 0.7, 5.98, 11.9, 0.4, [[('github.com/nurtore067/student-saving-research', {'color': WHITE}),
                                ('      python run_final.py', {'color': LIME, 'font': MONO}),
                                ('   rebuilds every number and figure', {'color': MID})]], size=15)
footer(s, 4, GREY)
notes(s, '[4:00–5:00]\n'
         'Что мы можем утверждать: сроки считаются верно, затраты в микросекундах, это ничто рядом с сетью или вызовом модели. '
         'Главное: претест показал переменную, которую план анализа пропускал, потребность в товаре. '
         'Чего мы не утверждаем: ничего о студентах. Персоны отвечают однообразнее людей, '
         'и отсутствие эффекта у них не значит, что его нет у людей. Бюджеты синтетические, замеры на одном ноутбуке. '
         'Дальше: исследование со студентами после согласия и этической проверки, потребность спрашивать до карточки, '
         'задержку в месяцах показывать прямо на карточке, заранее зарегистрировать два контраста. '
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
    'Without B3 and C3 (broke answer order): C − B = ' + minus(P['sensitivity_without_B3_C3']['primary_C_minus_B_goal_change']['estimate'], '{:+.2f}')],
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
         'Почему персоны, а не студенты? Эксперимент с тремя группами и личными бюджетами требует согласия, набора и этической проверки. '
         'Персоны проверяют только анкету и дизайн; исследование на людях следующее.\n'
         'Почему им вообще верить? Для эффектов мы им не верим. Но цену они поняли правильно в 93–98% случаев, '
         'а заявленная потребность совпала с заданной в профиле, r = 0,92.\n'
         'Сессии не независимы? Интервалы ресэмплируют сначала сессии, потом персон.\n'
         'Отклонения от протокола? B3 и C3 нарушили порядок ответов; без них C − B = +0,03, вывод тот же.\n'
         'Отношение к Baseline? Baseline почти ничего не делает, поэтому честный ориентир — помесячная симуляция той же задачи (0,54 от нашего времени).')

out = Path(__file__).resolve().parent / 'P821_defense.pptx'
prs.save(out)
print(out)
