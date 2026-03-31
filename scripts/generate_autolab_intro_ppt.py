from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE, MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


OUTPUT_PATH = Path(__file__).resolve().parents[1] / "deliverables" / "AutoLab_Client_2Pager_Generic_CN.pptx"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

BG = RGBColor(9, 14, 24)
BG_2 = RGBColor(17, 28, 43)
PANEL = RGBColor(20, 31, 48)
PANEL_2 = RGBColor(26, 40, 61)
TEXT = RGBColor(242, 246, 250)
MUTED = RGBColor(161, 174, 189)
TEAL = RGBColor(52, 211, 195)
TEAL_SOFT = RGBColor(25, 105, 101)
GOLD = RGBColor(250, 204, 21)
BLUE = RGBColor(77, 163, 255)
WHITE = RGBColor(255, 255, 255)

FONT_HEAD = "Aptos Display"
FONT_BODY = "Aptos"


def add_full_rect(slide, left, top, width, height, color, transparency=0.0, line_color=None, line_width=1.0):
    shape = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.fill.transparency = transparency
    shape.line.color.rgb = line_color or color
    shape.line.width = Pt(line_width)
    if line_color is None:
        shape.line.fill.background()
    return shape


def add_round_rect(slide, left, top, width, height, color, transparency=0.0, line_color=None, line_width=1.0):
    shape = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.fill.transparency = transparency
    shape.line.color.rgb = line_color or color
    shape.line.width = Pt(line_width)
    if line_color is None:
        shape.line.fill.background()
    return shape


def add_circle(slide, left, top, size, fill_color=None, transparency=0.0, line_color=None, line_width=1.0):
    shape = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.OVAL, left, top, size, size)
    if fill_color is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
        shape.fill.transparency = transparency
    if line_color is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(line_width)
    return shape


def add_line(slide, x1, y1, x2, y2, color, width=1.5):
    line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x1, y1, x2, y2)
    line.line.color.rgb = color
    line.line.width = Pt(width)
    return line


def add_textbox(
    slide,
    left,
    top,
    width,
    height,
    text,
    *,
    font_size=18,
    color=TEXT,
    bold=False,
    font_name=FONT_BODY,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    margin=0.05,
):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin)
    tf.margin_bottom = Inches(margin)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    font = run.font
    font.name = font_name
    font.size = Pt(font_size)
    font.bold = bold
    font.color.rgb = color
    return box


def add_bullets(slide, left, top, width, height, items, *, font_size=18, color=TEXT, bullet_color=TEAL):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    tf.clear()
    for index, item in enumerate(items):
        p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        r1 = p.add_run()
        r1.text = "• "
        r1.font.name = FONT_BODY
        r1.font.size = Pt(font_size)
        r1.font.bold = True
        r1.font.color.rgb = bullet_color
        r2 = p.add_run()
        r2.text = item
        r2.font.name = FONT_BODY
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = color
    return box


def decorate_background(slide):
    add_full_rect(slide, 0, 0, SLIDE_W, SLIDE_H, BG)
    add_full_rect(slide, Inches(8.9), Inches(-0.2), Inches(5.2), Inches(7.9), BG_2, transparency=0.0)
    add_circle(slide, Inches(10.6), Inches(-0.55), Inches(3.1), fill_color=TEAL_SOFT, transparency=0.70)
    add_circle(slide, Inches(9.65), Inches(4.7), Inches(3.6), fill_color=BLUE, transparency=0.84)
    add_circle(slide, Inches(-0.8), Inches(5.8), Inches(2.4), fill_color=TEAL_SOFT, transparency=0.80)
    add_line(slide, Inches(0.65), Inches(0.62), Inches(2.05), Inches(0.62), TEAL, width=2.2)


def add_tag(slide, left, top, text, fill, width):
    pill = add_round_rect(slide, left, top, width, Inches(0.38), fill, transparency=0.12, line_color=fill, line_width=1.0)
    pill.adjustments[0] = 0.35
    add_textbox(
        slide,
        left + Inches(0.03),
        top + Inches(0.03),
        width - Inches(0.06),
        Inches(0.25),
        text,
        font_size=11.5,
        color=WHITE,
        bold=True,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )


def build_slide_1(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    decorate_background(slide)

    add_textbox(slide, Inches(0.7), Inches(0.42), Inches(2.0), Inches(0.3), "AUTOLAB", font_size=13, color=TEAL, bold=True)
    add_textbox(
        slide,
        Inches(0.7),
        Inches(0.9),
        Inches(6.5),
        Inches(1.55),
        "目标导向的\n闭环实验优化平台",
        font_size=28,
        color=TEXT,
        bold=True,
        font_name=FONT_HEAD,
    )
    add_textbox(
        slide,
        Inches(0.72),
        Inches(2.4),
        Inches(5.8),
        Inches(1.05),
        "从目标指标出发，自动生成下一轮实验或工艺参数；在真实结果回流后，持续更新模型、策略与决策。",
        font_size=16.5,
        color=MUTED,
    )

    add_tag(slide, Inches(0.72), Inches(3.38), "目标驱动", TEAL, Inches(1.08))
    add_tag(slide, Inches(1.92), Inches(3.38), "闭环优化", BLUE, Inches(1.08))
    add_tag(slide, Inches(3.12), Inches(3.38), "高成本试验", GOLD, Inches(1.35))
    add_tag(slide, Inches(4.62), Inches(3.38), "智能决策", TEAL, Inches(1.2))

    left_panel = add_round_rect(slide, Inches(0.65), Inches(4.15), Inches(6.0), Inches(2.55), PANEL, transparency=0.08, line_color=RGBColor(48, 68, 92), line_width=1.0)
    left_panel.adjustments[0] = 0.1
    add_textbox(slide, Inches(0.92), Inches(4.42), Inches(2.6), Inches(0.32), "核心能力", font_size=13, color=TEAL, bold=True)
    add_bullets(
        slide,
        Inches(0.9),
        Inches(4.78),
        Inches(5.45),
        Inches(1.55),
        [
            "以目标指标为起点，自动推荐下一轮更值得验证的实验或工艺组合",
            "在有限实验预算下平衡逼近目标、可行性约束与探索效率",
            "把模型分析、执行建议、结果回流与知识沉淀连接为持续优化闭环",
        ],
        font_size=15,
    )

    add_textbox(slide, Inches(0.92), Inches(6.2), Inches(2.8), Inches(0.25), "一句话价值", font_size=11.5, color=MUTED, bold=True)
    add_textbox(
        slide,
        Inches(0.92),
        Inches(6.38),
        Inches(5.45),
        Inches(0.32),
        "帮助团队更快逼近目标指标、目标性能与目标参数窗口。",
        font_size=13.5,
        color=TEXT,
        bold=True,
    )

    add_textbox(slide, Inches(7.2), Inches(0.82), Inches(4.7), Inches(0.32), "Closed-loop Optimization Loop", font_size=12, color=MUTED, bold=True)
    center_x = Inches(10.35)
    center_y = Inches(3.0)
    sizes = [Inches(3.65), Inches(2.9), Inches(2.15), Inches(1.4)]
    for idx, size in enumerate(sizes):
        color = [RGBColor(46, 78, 104), RGBColor(54, 103, 136), RGBColor(60, 133, 150), TEAL][idx]
        add_circle(slide, center_x - size / 2, center_y - size / 2, size, fill_color=None, line_color=color, line_width=1.5 if idx < 3 else 2.6)
    add_circle(slide, center_x - Inches(0.28), center_y - Inches(0.28), Inches(0.56), fill_color=GOLD, transparency=0.0, line_color=GOLD, line_width=1.0)
    add_textbox(slide, center_x - Inches(0.75), center_y + Inches(0.52), Inches(1.5), Inches(0.3), "Target", font_size=12, color=GOLD, bold=True, align=PP_ALIGN.CENTER)

    steps = [
        ("01", "定义目标\n与约束", Inches(7.25), Inches(1.25)),
        ("02", "生成首轮\n实验方案", Inches(11.25), Inches(1.55)),
        ("03", "执行实验\n回传结果", Inches(11.05), Inches(4.55)),
        ("04", "更新模型\n评估策略", Inches(7.0), Inches(4.75)),
        ("05", "生成下一轮\n更优方案", Inches(8.85), Inches(5.95)),
    ]
    for num, label, left, top in steps:
        card = add_round_rect(slide, left, top, Inches(1.65), Inches(0.9), PANEL_2, transparency=0.05, line_color=RGBColor(59, 86, 118), line_width=1.0)
        card.adjustments[0] = 0.18
        add_textbox(slide, left + Inches(0.08), top + Inches(0.08), Inches(0.36), Inches(0.2), num, font_size=11, color=TEAL, bold=True)
        add_textbox(slide, left + Inches(0.08), top + Inches(0.28), Inches(1.42), Inches(0.48), label, font_size=12.5, color=TEXT, bold=True)

    add_line(slide, Inches(8.9), Inches(2.0), Inches(9.55), Inches(2.35), TEAL, width=1.2)
    add_line(slide, Inches(11.2), Inches(2.15), Inches(10.95), Inches(2.45), BLUE, width=1.2)
    add_line(slide, Inches(11.0), Inches(4.65), Inches(10.75), Inches(3.75), TEAL, width=1.2)
    add_line(slide, Inches(8.55), Inches(4.9), Inches(9.4), Inches(3.85), BLUE, width=1.2)


def add_metric_card(slide, left, top, width, title, body, accent):
    card = add_round_rect(slide, left, top, width, Inches(1.7), PANEL, transparency=0.04, line_color=RGBColor(52, 72, 95), line_width=1.0)
    card.adjustments[0] = 0.12
    add_full_rect(slide, left, top, Inches(0.07), Inches(1.7), accent)
    add_textbox(slide, left + Inches(0.18), top + Inches(0.2), width - Inches(0.28), Inches(0.25), title, font_size=14, color=accent, bold=True)
    add_textbox(slide, left + Inches(0.18), top + Inches(0.52), width - Inches(0.28), Inches(0.9), body, font_size=13.5, color=TEXT)


def build_slide_2(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    decorate_background(slide)

    add_textbox(slide, Inches(0.7), Inches(0.45), Inches(2.4), Inches(0.28), "AUTOLAB / PRODUCT VALUE", font_size=11.5, color=MUTED, bold=True)
    add_textbox(slide, Inches(0.7), Inches(0.86), Inches(6.7), Inches(0.6), "产品价值、核心优势与适用问题", font_size=25, color=TEXT, bold=True, font_name=FONT_HEAD)
    add_textbox(slide, Inches(0.72), Inches(1.48), Inches(6.8), Inches(0.45), "适用于多变量、高成本、低到中样本的目标导向优化问题。", font_size=15, color=MUTED)

    add_metric_card(
        slide,
        Inches(0.68),
        Inches(2.02),
        Inches(4.0),
        "更快逼近目标",
        "从目标性能或目标指标出发，在有限试验次数内更快锁定值得验证的参数方向。",
        TEAL,
    )
    add_metric_card(
        slide,
        Inches(4.86),
        Inches(2.02),
        Inches(3.95),
        "更稳的决策",
        "融合多模型与不确定性评估，降低仅凭经验或单模型判断带来的试错风险。",
        BLUE,
    )
    add_metric_card(
        slide,
        Inches(8.98),
        Inches(2.02),
        Inches(3.62),
        "更完整的闭环",
        "从方案建议到结果回流形成持续学习机制，让数据积累持续转化为后续决策能力。",
        GOLD,
    )

    left_block = add_round_rect(slide, Inches(0.68), Inches(4.0), Inches(5.55), Inches(2.7), PANEL_2, transparency=0.03, line_color=RGBColor(52, 72, 95), line_width=1.0)
    left_block.adjustments[0] = 0.12
    add_textbox(slide, Inches(0.96), Inches(4.28), Inches(2.0), Inches(0.26), "适用问题类型", font_size=13, color=TEAL, bold=True)
    add_bullets(
        slide,
        Inches(0.94),
        Inches(4.62),
        Inches(4.95),
        Inches(1.65),
        [
            "高成本试验或验证流程中，需要尽快找到更优参数组合的问题",
            "多变量共同影响结果，且变量之间存在约束、边界或可行性要求的问题",
            "样本量有限，但希望持续利用历史结果提升下一轮决策质量的问题",
        ],
        font_size=14,
    )

    right_block = add_round_rect(slide, Inches(6.46), Inches(4.0), Inches(6.18), Inches(2.7), PANEL_2, transparency=0.03, line_color=RGBColor(52, 72, 95), line_width=1.0)
    right_block.adjustments[0] = 0.12
    add_textbox(slide, Inches(6.75), Inches(4.28), Inches(2.2), Inches(0.26), "客户可获得的价值", font_size=13, color=GOLD, bold=True)
    add_bullets(
        slide,
        Inches(6.72),
        Inches(4.62),
        Inches(5.55),
        Inches(1.45),
        [
            "减少无效试错，提升每一轮试验、验证或调参的投入产出效率",
            "让历史数据不只用于复盘，更能直接服务下一轮方案生成与决策",
            "逐步形成可复用的优化知识库，提升团队长期研发与优化能力",
        ],
        font_size=14,
    )

    bottom = add_round_rect(slide, Inches(6.78), Inches(5.96), Inches(5.5), Inches(0.48), BG_2, transparency=0.0, line_color=RGBColor(63, 88, 121), line_width=1.0)
    bottom.adjustments[0] = 0.28
    add_textbox(
        slide,
        Inches(7.0),
        Inches(6.05),
        Inches(5.1),
        Inches(0.22),
        "让优化过程从经验驱动，走向目标与数据协同驱动",
        font_size=12,
        color=TEXT,
        bold=True,
        align=PP_ALIGN.CENTER,
    )


def build_presentation():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    build_slide_1(prs)
    build_slide_2(prs)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUTPUT_PATH))


if __name__ == "__main__":
    build_presentation()
