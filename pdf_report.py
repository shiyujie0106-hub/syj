# -*- coding: utf-8 -*-
"""生成诊断报告 PDF（中文字体自动探测，找不到就退回 HTML）。"""

from __future__ import annotations

from datetime import date
from pathlib import Path

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",      # apt install fonts-wqy-zenhei
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
]


def find_font() -> str | None:
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            return p
    return None


def available() -> bool:
    return find_font() is not None


def build_pdf(title: str, meta: dict, kpis: list[tuple[str, str]],
              gaps: list[dict], path_rows: list[dict], courses: list[dict],
              version: str) -> bytes:
    from fpdf import FPDF

    font = find_font()
    if not font:
        raise RuntimeError("未找到中文字体")

    pdf = FPDF(unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_font("CN", "", font)
    pdf.add_page()
    W = pdf.w - 2 * pdf.l_margin

    DEEP = (20, 43, 72)
    BLUE = (57, 120, 213)
    GREY = (110, 122, 140)

    # 封面区
    pdf.set_fill_color(*DEEP)
    pdf.rect(0, 0, pdf.w, 46, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("CN", size=20)
    pdf.set_xy(pdf.l_margin, 12)
    pdf.cell(W, 10, "数途 · 课程—岗位匹配诊断报告")
    pdf.set_font("CN", size=9)
    pdf.set_xy(pdf.l_margin, 24)
    pdf.cell(W, 6, f"报告范围：{title}")
    pdf.set_xy(pdf.l_margin, 30)
    pdf.cell(W, 6, f"生成日期：{date.today().isoformat()}    指标版本：{version}")
    pdf.set_xy(pdf.l_margin, 36)
    pdf.cell(W, 6, meta.get("data_note", "")[:70])

    # KPI
    pdf.set_text_color(*DEEP)
    y = 56
    bw = W / max(len(kpis), 1)
    for i, (label, value) in enumerate(kpis):
        x = pdf.l_margin + i * bw
        pdf.set_xy(x, y)
        pdf.set_font("CN", size=16)
        pdf.cell(bw, 9, value)
        pdf.set_xy(x, y + 9)
        pdf.set_font("CN", size=8)
        pdf.set_text_color(*GREY)
        pdf.cell(bw, 5, label)
        pdf.set_text_color(*DEEP)

    def section(text: str, yy: float) -> float:
        pdf.set_draw_color(*BLUE)
        pdf.set_line_width(1.2)
        pdf.line(pdf.l_margin, yy + 2, pdf.l_margin + 3, yy + 2)
        pdf.set_xy(pdf.l_margin + 5, yy)
        pdf.set_font("CN", size=12)
        pdf.set_text_color(*DEEP)
        pdf.cell(W - 5, 6, text)
        return yy + 10

    def table(head: list[str], rows: list[list[str]], widths: list[float], yy: float) -> float:
        pdf.set_font("CN", size=8.5)
        pdf.set_fill_color(*DEEP)
        pdf.set_text_color(255, 255, 255)
        pdf.set_xy(pdf.l_margin, yy)
        for h, w in zip(head, widths):
            pdf.cell(w, 7, h, border=0, align="C", fill=True)
        yy += 7
        pdf.set_text_color(40, 40, 40)
        for r in rows:
            if yy > pdf.h - 28:
                pdf.add_page()
                yy = 20
            pdf.set_x(pdf.l_margin)
            for i, (v, w) in enumerate(zip(r, widths)):
                pdf.set_fill_color(247, 249, 252)
                pdf.cell(w, 6.6, str(v)[:26], border=0, align="C" if i else "L", fill=(r != rows[0]))
            yy += 6.6
            pdf.set_draw_color(230, 234, 242)
            pdf.line(pdf.l_margin, yy, pdf.l_margin + sum(widths), yy)
        return yy + 6

    y = 74
    y = section("一、能力覆盖与缺口", y)
    gap_rows = [[g["能力维度"], f'{g["岗位需求"]:.0f}', f'{g["课程覆盖"]:.2f}',
                 f'{g["缺口"]:.2f}', g["覆盖来源"]] for g in gaps]
    y = table(["能力维度", "需求", "覆盖", "缺口", "覆盖来源"], gap_rows,
              [34, 16, 18, 16, 78], y)

    y = section("二、补修路径", y)
    if path_rows:
        rows = [[r["学期"], r["课程"], f'{r["学分"]:g}', f'+{r["提升"]:.1f}',
                 f'{r["累计"]:.1f}%'] for r in path_rows]
        y = table(["学期", "课程", "学分", "提升", "累计"], rows, [22, 74, 16, 22, 24], y)
    else:
        pdf.set_font("CN", size=9)
        pdf.set_x(pdf.l_margin)
        pdf.cell(W, 6, "目标岗位缺口很小，无需补修课程。")
        y += 10

    y = section("三、已修课程", y)
    rows = [[c["课程"], c["学期"], f'{c["学分"]:g}'] for c in courses[:22]]
    table(["课程", "学期", "学分"], rows, [110, 28, 20], y)

    pdf.add_page()
    y = 20
    y = section("四、方法与局限", y)
    pdf.set_font("CN", size=9)
    pdf.set_text_color(60, 60, 60)
    for line in [
        "计算口径：c_i = Σ(学分×编码) ÷ Σ(学分×3)；M_j = Σ w_ij·c_i。",
        "编码 0—3：0 未发现覆盖 / 1 间接涉及 / 2 有明确教学内容 / 3 明确教学且含实践训练。",
        "本报告衡量的是课程体系对岗位技能的覆盖程度，不是毕业生就业率，也不是学生个人能力；",
        "不应以单一分数作为课程增删的唯一依据。岗位需求为示例编码，全量样本见计划书 4.8。",
    ]:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(W, 6, line)

    pdf.set_y(-18)
    pdf.set_font("CN", size=7.5)
    pdf.set_text_color(*GREY)
    pdf.cell(W, 5, f"数途 · 课程—岗位匹配诊断系统 ｜ {version} ｜ 自动生成，仅供课程规划参考",
             align="C")
    out = pdf.output()
    return bytes(out)
