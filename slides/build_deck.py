"""Build the 5-minute defense deck: python slides/build_deck.py -> slides/P821_defense.pptx"""
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'reports/figures'
R = json.loads((ROOT / 'data/processed/final_results.json').read_text(encoding='utf-8'))
NAVY, ORANGE, GREY, LIGHT, GREEN = (RGBColor(0x1F, 0x2D, 0x45), RGBColor(0xC8, 0x55, 0x3D),
                                    RGBColor(0x6B, 0x72, 0x80), RGBColor(0xF2, 0xF4, 0xF7), RGBColor(0x4E, 0x7A, 0x2E))

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def text(slide, x, y, w, h, runs, size=18, color=NAVY, bold=False, align=PP_ALIGN.LEFT):
    """runs: str or list of paragraphs; a paragraph is str or list of (text, dict(style))."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(6)
        for t, st in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run()
            r.text = t
            r.font.size = Pt(st.get('size', size))
            r.font.bold = st.get('bold', bold)
            r.font.color.rgb = st.get('color', color)
            r.font.name = 'Calibri'
    return tb


def box(slide, x, y, w, h, label, fill=LIGHT, fg=NAVY, size=14, bold=True, line=None):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.12
    s.fill.solid(); s.fill.fore_color.rgb = fill
    if line:
        s.line.color.rgb = line; s.line.width = Pt(1.5)
    else:
        s.line.fill.background()
    tf = s.text_frame; tf.word_wrap = True
    for i, part in enumerate(label.split('\n')):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = part
        r.font.size = Pt(size if i == 0 else size - 3); r.font.bold = bold if i == 0 else False
        r.font.color.rgb = fg; r.font.name = 'Calibri'
    return s


def arrow(slide, x1, y1, x2, y2):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = GREY; c.line.width = Pt(2)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement('{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd', {'type': 'triangle'})
    ln.append(tail)


def header(slide, title, n, timing):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.12))
    bar.fill.solid(); bar.fill.fore_color.rgb = ORANGE; bar.line.fill.background()
    text(slide, 0.6, 0.35, 11, 0.9, title, size=32, bold=True)
    text(slide, 0.6, 7.0, 9, 0.4, 'P821 · Nurtore & Akniet · Narxoz University', size=11, color=GREY)
    text(slide, 10.6, 7.0, 2.2, 0.4, f'{n}/5 · {timing}', size=11, color=GREY, align=PP_ALIGN.RIGHT)


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


p = R['personas']; f = R['benchmark_fits']
cb, ba = p['llm_contrasts']['primary_C_minus_B_goal_change'], p['llm_contrasts']['secondary_B_minus_A_purchase']

# 1 ---------------------------------------------------------------- problem
s = prs.slides.add_slide(BLANK)
header(s, '“Only 6 000 ₸ a month” — but how much later is my goal?', 1, '0:00–1:00')
box(s, 0.7, 1.6, 3.6, 2.2, '4 × 6 000 ₸\nwhat the offer shows', fill=LIGHT, size=34)
arrow(s, 4.45, 2.7, 5.25, 2.7)
box(s, 5.4, 1.6, 3.6, 2.2, '4 → 5 months\nwhat it costs the goal', fill=ORANGE, fg=RGBColor(255, 255, 255), size=34)
text(s, 9.4, 1.55, 3.6, 2.4, [[('Example: ', {'bold': True}), ('free 25 000 ₸/month, goal 80 000 ₸ left. Without headphones: 4 months. With installments: 5.', {})]], size=15, color=GREY)
text(s, 0.7, 4.3, 12, 0.5, [[('Gap: ', {'bold': True, 'color': ORANGE}),
     ('installment framing raises purchases, but students rarely see the delay to their own goal — and our Task 4 '
      'calculator was neither independently verified nor was the study design tested.', {})]], size=17)
text(s, 0.7, 5.2, 12, 1.6, [[('Contributions  ', {'bold': True, 'color': ORANGE})],
     '①  Calculator verified against an independent simulation     ②  Cost vs. a pre-stated 1 ms requirement',
     '③  A/B/C study pre-tested on 120 LLM personas — instead of rule-generated answers'], size=17)
notes(s, 'Студент видит «всего 6 000 в месяц», но не видит, что его цель отодвигается на месяц. '
         'Пример: свободно 25 000, до цели 80 000 — без покупки 4 месяца, с рассрочкой 5. '
         'Мы делаем калькулятор, который показывает эту задержку, и планируем эксперимент A/B/C с подачей цены. '
         'Пробел: в Task 4 калькулятор не был независимо проверен, а дизайн исследования не тестировался. '
         'Наш вклад — три пункта на слайде.  (~60 c)')

# 2 ---------------------------------------------------------------- method
s = prs.slides.add_slide(BLANK)
header(s, 'Method: one calculator, three checks', 2, '1:00–2:30')
box(s, 0.6, 1.5, 3.0, 1.3, '330 synthetic budgets\nstress-test, seeds 3242–3245')
box(s, 4.3, 1.5, 3.4, 1.3, 'Calculator\nF = I − E − D,  T₀,  T₁ (Eqs 1–3)', fill=NAVY, fg=RGBColor(255, 255, 255))
arrow(s, 3.6, 2.15, 4.3, 2.15)
box(s, 8.6, 1.0, 4.2, 1.05, 'TQ1 · Correctness\nvs month-by-month reference + 97 edge cases', line=GREEN, fill=RGBColor(255, 255, 255))
box(s, 8.6, 2.3, 4.2, 1.05, 'TQ2 · Cost\n3 methods · loads 1–10 000 · 5 sessions', line=GREEN, fill=RGBColor(255, 255, 255))
arrow(s, 7.7, 2.0, 8.6, 1.55); arrow(s, 7.7, 2.3, 8.6, 2.8)
box(s, 0.6, 4.2, 3.0, 1.4, '120 personas\n40 per group · budget, habits,\ngoal, headphone state')
box(s, 4.3, 4.2, 3.4, 1.4, 'A / B / C cards\nA total price · B installment\nC installment + personal advice')
box(s, 8.6, 4.2, 4.2, 1.4, 'TQ3 · LLM respondents\n12 sessions, each sees ONE group\npre → card → post', line=ORANGE, fill=RGBColor(255, 255, 255))
arrow(s, 3.6, 4.9, 4.3, 4.9); arrow(s, 7.7, 4.9, 8.6, 4.9)
text(s, 0.6, 5.95, 12.3, 1.0, [[('Statistics: ', {'bold': True}),
     ('hierarchical bootstrap (sessions → blocks), paired differences, fit time = a + b·n;  '
      'contrasts C−B (attainability change) and B−A (purchase intention) with session-cluster CIs.', {})]], size=15, color=GREY)
notes(s, 'Калькулятор считает свободные деньги и два срока — без покупки и с рассрочкой. '
         'Проверка 1: сверяем с независимой помесячной симуляцией и граничными случаями. '
         'Проверка 2: время работы, три метода, включая симуляцию, решающую ту же задачу, нагрузки от 1 до 10 000, 5 сессий. '
         'Проверка 3: опрос студентов мы не проводили — эксперимент с тремя группами и вопросами о личных деньгах требует согласия, набора и этической проверки. Поэтому сначала проверили дизайн A/B/C на 120 ИИ-персонах. '
         'Каждая сессия видит только одну группу — как в межгрупповом эксперименте; сначала ответы «до», потом карточка. '
         'Это предварительный тест анкеты, а не данные о студентах.  (~90 c)')

# 3 ---------------------------------------------------------------- results
s = prs.slides.add_slide(BLANK)
header(s, 'Results: correct, fast — and personas ignore the framing', 3, '2:30–4:00')
s.shapes.add_picture(str(FIG / 'final_latency_vs_load.png'), Inches(0.5), Inches(1.35), height=Inches(3.6))
s.shapes.add_picture(str(FIG / 'final_personas.png'), Inches(5.6), Inches(1.45), width=Inches(7.4))
text(s, 0.5, 5.15, 4.9, 1.8, [
    [('0 / 427', {'bold': True, 'color': GREEN, 'size': 26}), ('  mismatches vs reference', {})],
    [(f"{f['requirement']['single_profile_median_us']:.0f} µs", {'bold': True, 'color': GREEN, 'size': 26}),
     ('  per profile  (requirement < 1 000 µs)', {})],
    [('0.54×', {'bold': True, 'color': GREY, 'size': 22}), ('  same-task simulation is faster → cost is output building', {'size': 13})]], size=15)
text(s, 5.8, 4.55, 7.2, 2.4, [
    [(f"C−B = {cb['estimate']:+.2f} [{cb['ci_low']:.2f}, {cb['ci_high']:.2f}]", {'bold': True, 'color': ORANGE, 'size': 20}),
     ('  attainability change', {})],
    [(f"B−A = {ba['estimate']:+.2f} [{ba['ci_low']:.2f}, {ba['ci_high']:.2f}]", {'bold': True, 'color': ORANGE, 'size': 20}),
     ('  purchase intention', {})],
    [(f"r = {p['need_model']['corr_need_purchase']:.2f}", {'bold': True, 'color': NAVY, 'size': 20}),
     (f"  need → purchase;  R² {p['need_model']['r2_with_need']:.2f} vs {p['need_model']['r2_condition_only']:.3f} for group", {})]], size=15)
notes(s, 'Корректность: 0 расхождений на 330 профилях и 97 граничных случаях. '
         'Скорость: один профиль — 16 микросекунд при требовании меньше 1 миллисекунды, запас примерно в 40 раз; '
         '1,27 мкс на профиль. Интересно: помесячная симуляция быстрее — время уходит на проверку входа и сборку ответа, а не на арифметику. '
         'Персоны: эффекта подачи цены и подсказки нет — оба контраста около нуля, интервалы включают ноль. '
         'Покупку определяет потребность в наушниках: r = 0,75, а группа почти ничего не объясняет. '
         'Старый генератор на правилах давал эффект C−B, потому что мы сами заложили его в формулы.  (~90 c)')

# 4 ---------------------------------------------------------------- conclusion
s = prs.slides.add_slide(BLANK)
header(s, 'Conclusion, limitations, next step', 4, '4:00–5:00')
box(s, 0.6, 1.5, 3.9, 3.4, 'What we showed\n\n✔ Timelines are correct\n✔ Cost is negligible\n(µs vs ms network / s LLM)\n✔ Pre-test exposed a missing\ncovariate: product need', fill=LIGHT, size=20)
box(s, 4.75, 1.5, 3.9, 3.4, 'Limitations\n\nLLM personas ≠ students:\nless varied, stereotyped\nNull here ≠ null in people\nSynthetic budgets · one laptop\n2 sessions broke answer order', fill=LIGHT, size=20)
box(s, 8.9, 1.5, 3.9, 3.4, 'Next: human study\n\nMeasure need before card\nShow delay in months on card\nPower for a small effect\nPre-register C−B, B−A', fill=NAVY, fg=RGBColor(255, 255, 255), size=20)
text(s, 0.6, 5.4, 12.2, 1.3, [[('Reproduce: ', {'bold': True}), ('github.com/nurtore067/student-saving-research  ·  ', {}),
     ('python run_final.py', {'bold': True, 'color': ORANGE}), ('  →  every number and figure', {})]], size=18)
notes(s, 'Итог: сроки считаются верно, затраты ничтожны по сравнению с сетью или вызовом модели. '
         'Главное: предварительный тест показал, что в анализе не учитывалась потребность в товаре — это и есть то, что мы исправляем. '
         'Ограничения честно: ИИ-персоны не студенты, их ответы менее разнообразны; отсутствие эффекта у ИИ не значит, что его нет у людей. '
         'Две сессии нарушили порядок ответов — без них вывод тот же. '
         'Следующий шаг — реальное исследование: измерить потребность до карточки, показывать задержку в месяцах, рассчитать выборку. '
         'Всё воспроизводится одной командой. Спасибо!  (~60 c)')

# 5 ---------------------------------------------------------------- backup
s = prs.slides.add_slide(BLANK)
header(s, 'Backup for Q&A', 5, 'questions')
text(s, 0.6, 1.3, 6.2, 5.5, [
    [('Equations', {'bold': True, 'color': ORANGE})],
    'F = I − E − D,  R = max(0, G − S),  H = F − 6000',
    'T₀ = ⌈R / F⌉ if F > 0',
    'T₁ = ⌈R / H⌉ if H > 0 and R ≤ 4H;  else 4 + ⌈(R − 4H)⁺ / F⌉',
    'No timeline if F ≤ 0 or H < 0 (warning)',
    [('Branches in workload', {'bold': True, 'color': ORANGE})],
    '244 during installments · 44 after · 42 infeasible',
    [('Benchmark', {'bold': True, 'color': ORANGE})],
    'i5-13420H · 15.7 GB · Win 11 · Python 3.12.10 · commit d901d04',
    'GC off in timed region · 5 × 100 blocks · 0 / 7 500 errors',
    f"fit: a = {f['Proposed']['a_us']:.0f} µs, b = {f['Proposed']['b_us_per_profile']:.2f} µs/profile"], size=15)
text(s, 7.1, 1.3, 5.7, 5.5, [
    [('Why LLM personas, not students?', {'bold': True, 'color': ORANGE})],
    'We did not survey students: a 3-group study on personal budgets needs consent, recruitment and ethics review. Personas only pre-test the instrument; the human study is next.',
    [('Why trust them at all?', {'bold': True, 'color': ORANGE})],
    'We don’t for effects. They got the price right (93–98%) and need tracked the given situation (r = 0.92).',
    [('Sessions not independent?', {'bold': True, 'color': ORANGE})],
    'CIs resample sessions, then personas.',
    [('Protocol deviations?', {'bold': True, 'color': ORANGE})],
    f"B3, C3 broke order → excluded: C−B {p['sensitivity_without_B3_C3']['primary_C_minus_B_goal_change']['estimate']:+.2f}, unchanged.",
    [('Baseline ratio?', {'bold': True, 'color': ORANGE})],
    'Not inefficiency: Baseline does almost nothing; same-task MonthSim is the fair comparator.'], size=14)
notes(s, 'Запасной слайд — открываем только при вопросах.')

out = Path(__file__).resolve().parent / 'P821_defense.pptx'
prs.save(out)
print(out)
