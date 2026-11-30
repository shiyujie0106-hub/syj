# -*- coding: utf-8 -*-
"""
数途 · 课程—岗位匹配诊断系统
==============================
一个可部署的 Streamlit 原型，面向两类用户：

  1) 学生端：选择已修课程 → 选定目标岗位 → 得到“能力覆盖度 / 缺口 / 学习路径”，
     并导出可直接交给老师或放进作品集的诊断报告。
  2) 院系端：把 N 名学生的修读情况聚合，看课程体系在“岗位能力”上的覆盖热力图与缺口排序。

设计原则（对应《数途商业计划书》）：
  · 分数只有一个口径：7.3 的“学分加权覆盖度”，任何数字都能用公式复算出来；
  · 每个结论都能溯源：能力编码有依据、岗位有说明、方法有页面、报告带版本号；
  · 页面只保留三步：选课 → 选岗 → 看结果，不做多余的滑块与隐藏页签。

运行：  streamlit run app.py
"""

from __future__ import annotations

import random
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from data import (
    CONFIG, COURSES, COURSE_BY_NAME, COURSE_ORDER, DATA_NOTE, DEPT_NAME,
    DEPT_STUDENTS, DIM_KEYS, DIM_NAME, JOBS, TERM_LABELS, VERSION,
    preset_courses,
)

# Streamlit 1.49 起把 use_container_width 换成了 width="stretch"；两个版本都兼容。
try:
    from packaging.version import Version

    _MODERN = Version(st.__version__) >= Version("1.49")
except Exception:  # noqa: BLE001
    _MODERN = False
W = {"width": "stretch"} if _MODERN else {"use_container_width": True}

st.set_page_config(
    page_title="数途 · 课程—岗位匹配诊断",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

CSS = """
<style>
  .block-container { padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1240px; }
  #MainMenu, footer { visibility: hidden; }
  header[data-testid="stHeader"] { background: transparent; height: 0; }
  [data-testid="stSidebarNav"] { display: none; }
  [data-testid="stAppDeployButton"] { display: none; }
  [data-testid="stDecoration"] { display: none; }

  html, body, .stApp, [class*="st-"] {
      font-family: "PingFang SC","Microsoft YaHei","Noto Sans SC",system-ui,-apple-system,sans-serif;
  }
  .stApp { background: #F5F7FB; }

  /* ---------- hero ---------- */
  .hero {
      position: relative; overflow: hidden;
      border-radius: 20px; padding: 24px 28px 22px;
      background: linear-gradient(118deg,#1E3A8A 0%,#312E81 46%,#0E7490 100%);
      color: #fff; box-shadow: 0 14px 34px rgba(30,58,138,.20);
  }
  .hero:after {
      content:""; position:absolute; right:-70px; top:-90px; width:260px; height:260px;
      border-radius:50%; background:rgba(255,255,255,.07);
  }
  .hero .kicker { font-size: 11px; letter-spacing: 2.2px; opacity: .72; }
  .hero h1 { font-size: 26px; line-height:1.3; margin: 7px 0 6px; font-weight: 700; letter-spacing:.3px; }
  .hero p { margin: 0; font-size: 13px; line-height: 1.75; color: rgba(255,255,255,.82); max-width: 760px; }
  .pills { display:flex; gap:8px; margin-top:14px; flex-wrap:wrap; }
  .pill {
      background: rgba(255,255,255,.13); border:1px solid rgba(255,255,255,.18);
      border-radius: 999px; padding: 4px 12px; font-size: 11.5px; color:#fff;
  }

  /* ---------- section title ---------- */
  .sec { display:flex; align-items:baseline; gap:9px; margin: 2px 0 10px; }
  .sec i { width:4px; height:14px; border-radius:2px; background:#4F46E5; display:block; }
  .sec span { font-size: 15px; font-weight: 700; color:#0F172A; }
  .sec em { font-style: normal; font-size: 11.5px; color:#94A3B8; }

  /* ---------- kpi ---------- */
  .kpi {
      background:#fff; border:1px solid #E6EAF2; border-radius:16px;
      padding:14px 17px 13px; height:100%;
      box-shadow: 0 1px 2px rgba(16,24,40,.04);
  }
  .kpi .lbl { font-size:12px; color:#64748B; margin-bottom:6px; }
  .kpi .val { font-size:28px; font-weight:700; color:#0F172A; line-height:1.05; letter-spacing:-.5px; }
  .kpi .val small { font-size:13px; font-weight:600; color:#94A3B8; margin-left:2px; }
  .kpi .sub { font-size:11px; color:#94A3B8; margin-top:6px; line-height:1.5; }
  .kpi.a { border-top:3px solid #4F46E5; }
  .kpi.b { border-top:3px solid #06B6D4; }
  .kpi.c { border-top:3px solid #F59E0B; }
  .kpi.d { border-top:3px solid #10B981; }

  /* ---------- job card ---------- */
  .jobbox {
      border:1px solid #E6EAF2; border-radius:14px; padding:14px 16px;
      background: linear-gradient(180deg,#FFFFFF,#FAFBFE);
  }
  .jobbox h4 { margin:0 0 7px; font-size:15px; color:#0F172A; font-weight:700; }
  .jobbox .meta { font-size:12px; color:#64748B; line-height:1.65; }
  .jobbox .meta b { color:#1E3A8A; }
  .chip { display:inline-block; padding:2px 9px; border-radius:999px; font-size:10.5px;
          background:#EEF2FF; color:#3730A3; margin: 0 4px 4px 0; }
  .chip.g { background:#ECFDF5; color:#047857; }
  .chip.s { background:#F1F5F9; color:#475569; }

  .bar { height:8px; border-radius:999px; background:#EEF2FF; overflow:hidden; }
  .bar > i { display:block; height:100%; border-radius:999px;
             background:linear-gradient(90deg,#4F46E5,#06B6D4); }

  .note { font-size:11.5px; color:#64748B; line-height:1.7; }
  .warnbox { background:#FFFBEB; border:1px solid #FDE68A; border-radius:12px;
             padding:10px 14px; font-size:12px; color:#92400E; line-height:1.7; }
  .okbox { background:#ECFDF5; border:1px solid #A7F3D0; border-radius:12px;
           padding:10px 14px; font-size:12px; color:#065F46; line-height:1.7; }
  .infobox { background:#EEF2FF; border:1px solid #C7D2FE; border-radius:12px;
             padding:10px 14px; font-size:12px; color:#3730A3; line-height:1.7; }

  /* ---------- gap table ---------- */
  table.gap { width:100%; border-collapse:separate; border-spacing:0; font-size:12px;
              background:#fff; border:1px solid #E6EAF2; border-radius:14px; overflow:hidden; }
  table.gap th { background:#1E3A8A; color:#fff; font-weight:600; font-size:11px;
                 padding:8px 10px; text-align:left; letter-spacing:.3px; }
  table.gap td { padding:8px 10px; border-bottom:1px solid #F1F5F9; vertical-align:middle; }
  table.gap tr:last-child td { border-bottom:none; }
  table.gap tr:nth-child(even) td { background:#FCFDFF; }
  table.gap td.c { text-align:center; }
  .dot { display:inline-block; width:7px; height:7px; border-radius:50%;
         background:#E2E8F0; margin-right:3px; }
  .dot.on { background:#4F46E5; }
  .mini { display:inline-block; width:52px; height:6px; border-radius:999px;
          background:#EEF2FF; overflow:hidden; vertical-align:middle; margin-right:6px; }
  .mini > i { display:block; height:100%; background:linear-gradient(90deg,#4F46E5,#06B6D4); }
  .num { font-variant-numeric: tabular-nums; color:#334155; }
  .src { font-size:10px; color:#94A3B8; line-height:1.4; }
  .dim { font-weight:600; color:#0F172A; font-size:11.5px; }

  /* ---------- path grid ---------- */
  .pgrid { display:grid; grid-template-columns:1fr 1fr; gap:8px; }

  /* ---------- path ---------- */
  .pcard { position:relative; border:1px solid #E6EAF2; border-radius:14px;
           padding:12px 15px; background:#fff; margin-bottom:0; min-height:62px; }
  .pcard .term { display:inline-block; min-width:52px; text-align:center; font-size:10.5px;
                 font-weight:700; color:#fff; background:#1E3A8A; border-radius:6px;
                 padding:2px 7px; margin-right:8px; }
  .pcard .cname { font-weight:700; font-size:13.5px; color:#0F172A; }
  .pcard .why { font-size:11px; color:#94A3B8; margin-top:5px; }
  .pcard .gain { position:absolute; right:14px; top:12px; font-size:12px; font-weight:700;
                 color:#059669; background:#ECFDF5; border-radius:8px; padding:3px 9px; }

  /* ---------- widgets ---------- */
  .stButton > button, .stDownloadButton > button {
      border-radius: 10px; border:1px solid #E2E8F0; font-weight: 600; font-size: 12.5px;
      padding: .38rem .7rem; background:#fff; color:#0F172A; transition: all .15s ease;
  }
  .stButton > button:hover, .stDownloadButton > button:hover {
      border-color:#4F46E5; color:#3730A3; box-shadow:0 2px 10px rgba(79,70,229,.12);
  }
  div[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; border:1px solid #E6EAF2; }
  [data-testid="stSidebar"] { background:#fff; border-right:1px solid #E6EAF2; }
  [data-testid="stSidebar"] .block-container { padding-top: 1.1rem; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# 计算引擎
# ----------------------------------------------------------------------------
def dim_coverage(selected: list[str]) -> dict[str, float]:
    """每个能力维度的课程覆盖度，0—1。"""
    sel = [COURSE_BY_NAME[n] for n in selected if n in COURSE_BY_NAME]
    out: dict[str, float] = {}
    for k in DIM_KEYS:
        pool = ([c for c in sel if c[k] > 0]
                if CONFIG["dimension_denominator"] == "related" else sel)
        denom = sum(c["credits"] for c in pool) * 3
        num = sum(c["credits"] * c[k] for c in sel)
        out[k] = num / denom if denom else 0.0
    return out


def overall_coverage(cov: dict[str, float], demand: dict[str, int]) -> float:
    w = sum(demand[k] for k in DIM_KEYS)
    if not w:
        return 0.0
    return sum(demand[k] * cov[k] for k in DIM_KEYS) / w


def gap_frame(selected: list[str], cov: dict[str, float], demand: dict[str, int]) -> pd.DataFrame:
    rows = []
    for k in DIM_KEYS:
        need = demand[k]
        cover3 = round(cov[k] * 3, 2)
        basis = [n for n in selected if COURSE_BY_NAME[n][k] > 0]
        basis = sorted(basis, key=lambda n: -COURSE_BY_NAME[n][k])[:2]
        rows.append({
            "能力维度": DIM_NAME[k],
            "岗位需求": need,
            "课程覆盖": cover3,
            "缺口": max(round(need - cover3, 2), 0.0),
            "覆盖来源": "、".join(basis) if basis else "暂无课程覆盖",
        })
    return pd.DataFrame(rows).sort_values(["缺口", "岗位需求"],
                                          ascending=False).reset_index(drop=True)


def suggest_action(dim: str, gap: float, coverage3: float) -> str:
    """启发式建议动作：只作为讨论起点，不替代院系判断。"""
    has_course = any(c[dim] >= 2 for c in COURSES)
    if not has_course and gap > 0.8:
        return "新增课程"
    if coverage3 < 1.0 and gap > 0.8:
        return "强化实践"
    if gap > 0.5:
        return "写入目标"
    return "保持"


def _delta(selected: list[str], course: str, demand: dict[str, int]) -> float:
    return (overall_coverage(dim_coverage(selected + [course]), demand)
            - overall_coverage(dim_coverage(selected), demand))


def plan_path(selected: list[str], demand: dict[str, int], start_term: int) -> tuple[list[dict], float]:
    cap = CONFIG["max_courses_per_term"]
    chosen = list(selected)
    rows: list[dict] = []
    for t in range(start_term, 9):
        pool = [c["name"] for c in COURSES
                if c["name"] not in chosen and max(c["term"], start_term) == t]
        pool.sort(key=lambda n: -_delta(chosen, n, demand))
        for name in pool[:cap]:
            before = overall_coverage(dim_coverage(chosen), demand)
            chosen.append(name)
            after = overall_coverage(dim_coverage(chosen), demand)
            if after - before <= 1e-6:
                continue
            fixed = [DIM_NAME[k] for k in DIM_KEYS
                     if COURSE_BY_NAME[name][k] > 0 and demand[k] > 0]
            rows.append({
                "学期": TERM_LABELS[t], "课程": name,
                "学分": COURSE_BY_NAME[name]["credits"],
                "类别": COURSE_BY_NAME[name]["category"],
                "提升": round((after - before) * 100, 1),
                "累计": round(after * 100, 1),
                "补齐的能力": "、".join(fixed) if fixed else "—",
            })
    return rows, overall_coverage(dim_coverage(chosen), demand)


# ----------------------------------------------------------------------------
# 图形
# ----------------------------------------------------------------------------
PLOT_FONT = dict(family="PingFang SC, Microsoft YaHei, Noto Sans SC, sans-serif",
                 size=11.5, color="#334155")


def fig_radar(demand: dict[str, int], cov: dict[str, float]) -> go.Figure:
    labels = [DIM_NAME[k] for k in DIM_KEYS]
    need = [demand[k] for k in DIM_KEYS]
    have = [round(cov[k] * 3, 2) for k in DIM_KEYS]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=need + [need[0]], theta=labels + [labels[0]], fill="toself", name="岗位需求",
        line=dict(color="#4F46E5", width=2), fillcolor="rgba(79,70,229,0.08)",
        hovertemplate="%{theta}<br>岗位需求 %{r:.1f}<extra></extra>"))
    fig.add_trace(go.Scatterpolar(
        r=have + [have[0]], theta=labels + [labels[0]], fill="toself", name="课程覆盖",
        line=dict(color="#06B6D4", width=2), fillcolor="rgba(6,182,212,0.18)",
        hovertemplate="%{theta}<br>课程覆盖 %{r:.2f}<extra></extra>"))
    fig.update_layout(
        height=400, margin=dict(l=92, r=92, t=30, b=44),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=PLOT_FONT,
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(range=[0, 3], tickvals=[1, 2, 3],
                            tickfont=dict(size=9, color="#B0B8C8"),
                            gridcolor="#EDF1F7", linecolor="#EDF1F7", showline=False),
            angularaxis=dict(gridcolor="#EDF1F7", linecolor="#EDF1F7",
                             tickfont=dict(size=10.5, color="#334155")),
        ),
        legend=dict(orientation="h", y=-0.12, x=0.5, xanchor="center", font=dict(size=11)),
    )
    return fig


def fig_gap(demand: dict[str, int], cov: dict[str, float]) -> go.Figure:
    names = [DIM_NAME[k] for k in DIM_KEYS]
    fig = go.Figure()
    fig.add_trace(go.Bar(y=names, x=[demand[k] for k in DIM_KEYS], orientation="h",
                         name="岗位需求", marker=dict(color="#E0E7FF"),
                         hovertemplate="%{y} 需求 %{x}<extra></extra>"))
    fig.add_trace(go.Bar(y=names, x=[round(cov[k] * 3, 2) for k in DIM_KEYS], orientation="h",
                         name="课程覆盖", marker=dict(color="#4F46E5"),
                         hovertemplate="%{y} 覆盖 %{x:.2f}<extra></extra>"))
    fig.update_layout(
        barmode="overlay", height=330, margin=dict(l=6, r=16, t=26, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=PLOT_FONT,
        xaxis=dict(range=[0, 3], gridcolor="#EEF1F6", zeroline=False),
        yaxis=dict(autorange="reversed", gridcolor="rgba(0,0,0,0)"),
        legend=dict(orientation="h", y=1.12, x=0, font=dict(size=11)),
    )
    return fig


def fig_heatmap() -> go.Figure:
    z = [[COURSE_BY_NAME[n][k] for n in COURSE_ORDER] for k in DIM_KEYS]
    fig = go.Figure(go.Heatmap(
        z=z,
        x=[f"{COURSE_BY_NAME[n]['term_label']} {n}" for n in COURSE_ORDER],
        y=[DIM_NAME[k] for k in DIM_KEYS],
        colorscale=[[0, "#F8FAFC"], [0.34, "#C7D2FE"], [0.67, "#818CF8"], [1, "#3730A3"]],
        zmin=0, zmax=3, xgap=2, ygap=2,
        colorbar=dict(title=dict(text="编码", font=dict(size=10)), thickness=9, len=.8,
                      tickvals=[0, 1, 2, 3], tickfont=dict(size=9.5)),
        hovertemplate="%{x}<br>%{y}：覆盖等级 %{z}<extra></extra>",
    ))
    fig.update_layout(
        height=400, margin=dict(l=6, r=6, t=10, b=6),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=PLOT_FONT,
        xaxis=dict(tickangle=-55, tickfont=dict(size=8.5), automargin=True),
        yaxis=dict(tickfont=dict(size=10.5), automargin=True),
    )
    return fig


# ----------------------------------------------------------------------------
# UI 组件
# ----------------------------------------------------------------------------
def hero(kicker: str, title: str, desc: str, pills: list[str]):
    st.markdown(
        f'<div class="hero"><div class="kicker">{kicker}</div><h1>{title}</h1>'
        f'<p>{desc}</p><div class="pills">'
        + "".join(f'<span class="pill">{p}</span>' for p in pills)
        + "</div></div>", unsafe_allow_html=True)


def sec(title: str, hint: str = ""):
    hint_html = f"<em>{hint}</em>" if hint else ""
    st.markdown(f'<div class="sec"><i></i><span>{title}</span>{hint_html}</div>',
                unsafe_allow_html=True)


def kpi(label: str, value: str, suffix: str, sub: str, kind: str = "a"):
    st.markdown(
        f'<div class="kpi {kind}"><div class="lbl">{label}</div>'
        f'<div class="val">{value}<small>{suffix}</small></div>'
        f'<div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def job_card(job: dict):
    chips = [f'<span class="chip">{job["direction"]}</span>',
             f'<span class="chip s">{job["city"]}</span>',
             f'<span class="chip s">{job["degree"]}</span>']
    if job["degree"] == "本科":
        chips.append('<span class="chip g">本科可报</span>')
    st.markdown(
        f'<div class="jobbox"><h4>{job["name"]}</h4>'
        f'<div style="margin-bottom:7px">{"".join(chips)}</div>'
        f'<div class="meta">月薪估算 <b>{job["salary"][0]}–{job["salary"][1]}k</b>'
        f'（按报告 4.9 年薪区间折算）<br>{job["note"]}</div></div>',
        unsafe_allow_html=True)


def gap_table_html(df: pd.DataFrame, last_col: str = "覆盖来源（Top2 课程）") -> str:
    body = []
    for _, r in df.iterrows():
        dots = "".join(f'<span class="dot{" on" if i < r["岗位需求"] else ""}"></span>'
                       for i in range(3))
        gap = r["缺口"]
        color = "#059669" if gap <= 0.5 else ("#D97706" if gap <= 1.2 else "#DC2626")
        body.append(
            f'<tr><td class="dim">{r["能力维度"]}</td>'
            f'<td class="c">{dots}</td>'
            f'<td><span class="mini"><i style="width:{min(r["课程覆盖"] / 3 * 100, 100):.0f}%"></i></span>'
            f'<span class="num">{r["课程覆盖"]:.2f}</span></td>'
            f'<td class="c"><span class="num" style="color:{color};font-weight:700">{gap:.2f}</span></td>'
            f'<td class="src">{r["覆盖来源"]}</td></tr>')
    return ('<table class="gap">'
            '<colgroup><col style="width:19%"><col style="width:13%"><col style="width:19%">'
            '<col style="width:11%"><col style="width:38%"></colgroup>'
            '<thead><tr><th>能力维度</th><th class="c">需求</th>'
            '<th>覆盖</th><th class="c">缺口</th>'
            f'<th>{last_col}</th></tr></thead><tbody>{"".join(body)}</tbody></table>')


def build_report_html(job, selected, cov, demand, score, gaps, path, final_score) -> str:
    gap_rows = "".join(
        f"<tr><td>{r['能力维度']}</td><td class='c'>{r['岗位需求']:.0f}</td>"
        f"<td class='c'>{r['课程覆盖']:.2f}</td><td class='c'>{r['缺口']:.2f}</td>"
        f"<td>{r['覆盖来源']}</td></tr>" for _, r in gaps.iterrows())
    path_rows = "".join(
        f"<tr><td class='c'>{r['学期']}</td><td>{r['课程']}</td><td class='c'>{r['学分']:g}</td>"
        f"<td class='c'>+{r['提升']:.1f}</td><td class='c'>{r['累计']:.1f}%</td>"
        f"<td>{r['补齐的能力']}</td></tr>" for r in path)
    course_rows = "".join(
        f"<tr><td>{n}</td><td class='c'>{COURSE_BY_NAME[n]['term_label']}</td>"
        f"<td class='c'>{COURSE_BY_NAME[n]['credits']:g}</td>"
        f"<td>{COURSE_BY_NAME[n]['category']}</td></tr>" for n in selected)
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>数途诊断报告 · {job['name']}</title>
<style>
 body{{font-family:"PingFang SC","Microsoft YaHei",sans-serif;color:#0F172A;max-width:860px;
   margin:36px auto;padding:0 22px;line-height:1.75;background:#fff}}
 h1{{font-size:24px;margin:0 0 4px}} h2{{font-size:15px;margin:26px 0 10px;color:#1E3A8A;
   border-left:4px solid #4F46E5;padding-left:9px}}
 .hero{{background:linear-gradient(118deg,#1E3A8A,#0E7490);color:#fff;border-radius:14px;
   padding:20px 24px;margin-bottom:18px}}
 .meta{{font-size:12px;color:rgba(255,255,255,.82);line-height:1.8}}
 table{{width:100%;border-collapse:collapse;font-size:12px;margin:8px 0 4px}}
 th{{background:#1E3A8A;color:#fff;font-weight:600;padding:7px 9px;text-align:left}}
 td{{border-bottom:1px solid #E6EAF2;padding:6px 9px;vertical-align:top}}
 td.c,th.c{{text-align:center}}
 .big{{display:flex;gap:10px;margin:12px 0}}
 .box{{flex:1;border:1px solid #E6EAF2;border-radius:10px;padding:11px 13px}}
 .box b{{display:block;font-size:22px;color:#1E3A8A}}
 .box span{{font-size:11px;color:#64748B}}
 .note{{background:#F8FAFC;border:1px solid #E6EAF2;border-radius:10px;padding:12px 16px;
   font-size:11.5px;color:#475569;line-height:1.8}}
 footer{{margin-top:24px;font-size:10.5px;color:#94A3B8;border-top:1px solid #E6EAF2;padding-top:9px}}
</style></head><body>
<div class="hero"><h1>课程—岗位匹配诊断报告</h1>
<div class="meta">目标岗位：{job['name']}（{job['direction']} · {job['city']} · {job['degree']}）<br>
报告日期：{date.today().isoformat()}　｜　指标版本：{VERSION}　｜　数据说明：{DATA_NOTE}</div></div>

<div class="big">
  <div class="box"><b>{score*100:.1f}%</b><span>当前综合覆盖度</span></div>
  <div class="box"><b>{int((gaps['缺口']>0.5).sum())} 项</b><span>明显缺口（缺口&gt;0.5）</span></div>
  <div class="box"><b>{len(path)} 门</b><span>建议补修课程</span></div>
  <div class="box"><b>{final_score*100:.1f}%</b><span>补修后预计覆盖度</span></div>
</div>

<h2>一、已修课程（{len(selected)} 门，合计 {sum(COURSE_BY_NAME[n]['credits'] for n in selected):g} 学分）</h2>
<table><tr><th>课程</th><th class="c">学期</th><th class="c">学分</th><th>类别</th></tr>{course_rows}</table>

<h2>二、能力覆盖与缺口</h2>
<table><tr><th>能力维度</th><th class="c">岗位需求</th><th class="c">课程覆盖</th>
<th class="c">缺口</th><th>覆盖来源</th></tr>{gap_rows}</table>

<h2>三、补修路径</h2>
<table><tr><th class="c">学期</th><th>课程</th><th class="c">学分</th><th class="c">提升</th>
<th class="c">累计覆盖度</th><th>补齐的能力</th></tr>{path_rows}</table>

<h2>四、方法与局限</h2>
<div class="note"><b>计算口径：</b>某能力维度覆盖度 = Σ(课程学分 × 该维度编码) ÷ Σ(课程学分 × 3)；
编码 0—3 表示“未发现明确覆盖 / 间接涉及 / 有明确教学内容 / 明确教学且含实践训练”。
综合覆盖度按岗位需求加权平均：Σ(需求 × 覆盖度) ÷ Σ(需求)。<br><br>
<b>本报告的局限：</b>①岗位需求为示例编码（10 个岗位），尚未经过双人独立编码与专家评阅；
②覆盖度反映培养方案与课程大纲上的覆盖情况，不等于毕业生实际胜任力；
③不对个人就业结果作任何预测或保证；④不应以单一分数作为课程增删的唯一依据。</div>

<footer>数途 · 课程—岗位匹配诊断系统 ｜ {VERSION} ｜ 本报告由学生自选课程自动生成，仅供课程规划参考</footer>
</body></html>"""


# ----------------------------------------------------------------------------
# 页面 1：学生诊断
# ----------------------------------------------------------------------------
def page_student():
    hero(
        "CAREER · CURRICULUM · EVIDENCE",
        "三步看清：你的课，离目标岗位还差什么",
        "选课 → 选岗 → 看结果。每个分数都由同一套公式算出来，每一门推荐课都写明补的是哪一项能力。",
        [f"<b>{len(JOBS)}</b> 个目标岗位", f"<b>{len(COURSES)}</b> 门课程",
         "<b>7</b> 项能力维度", f"指标版本 <b>{VERSION}</b>"],
    )
    st.write("")

    if "courses" not in st.session_state:
        st.session_state["courses"] = preset_courses(5)

    left, right = st.columns([1.3, 1], gap="large")

    with left:
        sec("① 选择你已修的课程", "可一键预填")
        preset_cols = st.columns(4)
        for col, (label, term) in zip(
                preset_cols, {"大一": 2, "大二": 4, "大三": 6, "大四": 8}.items()):
            with col:
                if st.button(label, key=f"p{term}", help=f"预填到 {TERM_LABELS[term]}"):
                    st.session_state["courses"] = preset_courses(term)
                    st.rerun()

        selected = st.multiselect(
            "已修课程", options=COURSE_ORDER, key="courses",
            format_func=lambda n: f"{COURSE_BY_NAME[n]['term_label']} · {n}",
            label_visibility="collapsed", placeholder="搜索或选择课程…",
        )
        total_credits = sum(COURSE_BY_NAME[n]["credits"] for n in selected)
        last_term = max([COURSE_BY_NAME[n]["term"] for n in selected], default=0)
        st.markdown(
            f'<div class="note">已选 <b>{len(selected)}</b> 门 · <b>{total_credits:g}</b> 学分'
            f' · 最近学期 <b>{TERM_LABELS.get(last_term, "—")}</b></div>',
            unsafe_allow_html=True)

    with right:
        sec("② 选择目标岗位", "默认最大出口")
        job_names = [j["name"] for j in JOBS]
        job_name = st.selectbox("目标岗位", job_names, index=0, label_visibility="collapsed")
        job = next(j for j in JOBS if j["name"] == job_name)
        job_card(job)

    if not selected:
        st.write("")
        st.markdown('<div class="warnbox">先选几门课，或点上面的「大一 / 大二 / 大三 / 大四」一键预填。</div>',
                    unsafe_allow_html=True)
        return

    demand = job["demand"]
    cov = dim_coverage(selected)
    score = overall_coverage(cov, demand)
    gaps = gap_frame(selected, cov, demand)
    n_gap = int((gaps["缺口"] > 0.5).sum())
    strongest = gaps.sort_values("缺口").iloc[0]

    st.write("")
    sec("③ 诊断结果", f"{job['name']} · 读到{TERM_LABELS.get(last_term, '—')}")
    c1, c2, c3, c4 = st.columns(4, gap="medium")
    with c1:
        kpi("综合覆盖度", f"{score*100:.1f}", "%", "按岗位需求加权的课程覆盖", "a")
    with c2:
        kpi("明显缺口", f"{n_gap}", "项", "缺口 > 0.5 的能力维度", "c")
    with c3:
        kpi("最扎实的一项", f"{strongest['课程覆盖']:.1f}", "/ 3", strongest["能力维度"], "b")
    with c4:
        kpi("已修学分", f"{total_credits:g}", "", f"{len(selected)} 门课程", "d")

    st.write("")
    st.markdown(
        f'<div class="bar"><i style="width:{max(score, 0.01) * 100:.1f}%"></i></div>'
        f'<div class="note" style="margin-top:6px">覆盖度 {score*100:.1f}% —— 这个岗位要求的'
        f'能力里，你的课程大约支撑了 {score*100:.0f}%。它不是“你有多强”，而是“你学的课覆盖了什么”。</div>',
        unsafe_allow_html=True)

    st.write("")
    sec("能力对照", "紫=岗位要求，青=你的课程覆盖")
    left2, right2 = st.columns([1, 1.05], gap="large")
    with left2:
        st.plotly_chart(fig_radar(demand, cov), **W, config={"displayModeBar": False})
    with right2:
        st.markdown(gap_table_html(gaps), unsafe_allow_html=True)
        st.markdown('<div class="note" style="margin-top:7px">'
                    '覆盖来源 = 已修课程中对该能力编码最高的两门；没有课的维度会直接标出来。</div>',
                    unsafe_allow_html=True)

    start_term = min(last_term + 1, 8)
    path, final_score = (plan_path(selected, demand, start_term) if last_term < 8 else ([], score))

    st.write("")
    sec("补修路径", "按先修顺序与每学期上限自动排")
    if not path:
        st.markdown('<div class="okbox">目标岗位的能力缺口已经很小，没有必须补修的课程。'
                    '可以把精力放到实践与项目经历上。</div>', unsafe_allow_html=True)
    else:
        st.markdown(
            f'<div class="infobox">建议补修 <b>{len(path)}</b> 门课，从 <b>{TERM_LABELS[start_term]}</b> 开始，'
            f'每学期最多 {CONFIG["max_courses_per_term"]} 门。修完后综合覆盖度 '
            f'<b>{score*100:.1f}% → {final_score*100:.1f}%</b>'
            f'（+{(final_score - score) * 100:.1f} 个百分点，已扣除课程之间的重合）。</div>',
            unsafe_allow_html=True)
        st.write("")
        cards = "".join(
            f'<div class="pcard"><span class="gain">+{row["提升"]:.1f}</span>'
            f'<span class="term">{row["学期"]}</span>'
            f'<span class="cname">{row["课程"]}</span> '
            f'<span class="chip s">{row["类别"]}</span>'
            f'<span class="chip">{row["学分"]:g} 学分</span>'
            f'<div class="why">补齐：{row["补齐的能力"]}　·　累计覆盖度 {row["累计"]:.1f}%</div></div>'
            for row in path)
        st.markdown(f'<div class="pgrid">{cards}</div>', unsafe_allow_html=True)

    st.write("")
    sec("导出", "交给老师、放进作品集")
    col_a, col_b = st.columns([1, 1.55], gap="large")
    with col_a:
        html = build_report_html(job, selected, cov, demand, score, gaps, path, final_score)
        st.download_button(
            "⬇  下载诊断报告（HTML）",
            data=html.encode("utf-8"),
            file_name=f"数途诊断报告_{job['name']}_{date.today().isoformat()}.html",
            mime="text/html", **W)
    with col_b:
        st.markdown('<div class="note" style="padding-top:6px">报告包含：已修课程清单、能力缺口表、'
                    '补修路径、方法与局限声明、指标版本号。双击即可打开，也可用浏览器「打印为 PDF」。</div>',
                    unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# 页面 2：院系诊断
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def sample_students(n: int, seed: int = 42) -> pd.DataFrame:
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        progress = rng.choices([2, 4, 6, 8], weights=[2, 4, 4, 3])[0]
        for c in COURSES:
            if c["term"] > progress:
                continue
            if c["category"] in ("专业选修", "实践") and rng.random() < 0.28:
                continue
            if c["category"] == "专业基础" and rng.random() < 0.05:
                continue
            rows.append({"学号": f"S{i+1:03d}", "课程": c["name"]})
    return pd.DataFrame(rows)


def page_dept():
    hero(
        "DEPARTMENT VIEW",
        "院系视角：这套课程体系，撑得住哪些岗位",
        "把学生的修读情况聚合成专业层面的能力覆盖，直接看出“哪门课在撑什么、哪块能力没人管”。",
        ["<b>7</b> 项能力维度", f"<b>{len(COURSES)}</b> 门课程", "课程 × 能力热力图", "可导出"],
    )
    st.write("")

    if st.toggle("显示数据来源与合规说明", value=False):
        st.markdown(
            f"""当前为 **{DEPT_NAME}** 的示例学生群体（按年级分布与选课概率模拟），用于演示聚合口径。
            真实使用时把院系提供的「学号—课程」表按同样两列上传即可；非公开数据须先取得院系书面授权，
            分析完成后按约定删除，报告不包含姓名学号等个人标识。""")

    up = st.file_uploader("上传「学号—课程」表（CSV，两列：学号、课程）", type=["csv"],
                          help="不上传则使用下面的示例群体；上传后按真实数据聚合，课程名需与本系统课程库一致。")
    if up is not None:
        try:
            df = pd.read_csv(up)
            df.columns = [str(c).strip() for c in df.columns]
            if "学号" not in df.columns or "课程" not in df.columns:
                st.error("CSV 需要两列，列名为「学号」和「课程」。")
                return
            df = df[df["课程"].isin(COURSE_ORDER)]
            if df.empty:
                st.error("没有识别到匹配的课程名称，请核对课程名。")
                return
            source_label = "上传数据"
        except Exception as exc:  # noqa: BLE001
            st.error(f"读取失败：{exc}")
            return
    else:
        n = st.slider("示例学生人数", min_value=10, max_value=120, value=DEPT_STUDENTS, step=5)
        df = sample_students(n)
        source_label = f"示例群体（{n} 人）"

    students = sorted(df["学号"].unique())
    per_student = {s: df.loc[df["学号"] == s, "课程"].tolist() for s in students}
    avg_cov = {k: sum(dim_coverage(per_student[s])[k] for s in students) / len(students)
               for k in DIM_KEYS}

    demand_pick = st.selectbox("对照岗位", ["（全部岗位平均）"] + [j["name"] for j in JOBS])
    if demand_pick == "（全部岗位平均）":
        demand = {k: max(1, round(sum(j["demand"][k] for j in JOBS) / len(JOBS))) for k in DIM_KEYS}
        demand_label = "全部岗位平均需求"
    else:
        demand = next(j for j in JOBS if j["name"] == demand_pick)["demand"]
        demand_label = demand_pick

    dept_score = overall_coverage(avg_cov, demand)
    gap_items = sorted([(k, demand[k] - avg_cov[k] * 3) for k in DIM_KEYS], key=lambda x: -x[1])
    covered = sum(1 for k in DIM_KEYS if demand[k] and avg_cov[k] * 3 >= demand[k] * 0.8)

    st.write("")
    c1, c2, c3, c4 = st.columns(4, gap="medium")
    with c1:
        kpi("学生数", f"{len(students)}", "人", source_label, "a")
    with c2:
        kpi("专业平均覆盖度", f"{dept_score*100:.1f}", "%", f"对照：{demand_label}", "b")
    with c3:
        kpi("最大缺口", DIM_NAME[gap_items[0][0]], "", f"缺口 {gap_items[0][1]:.2f}", "c")
    with c4:
        kpi("达标维度", f"{covered}", f" / {len(DIM_KEYS)}", "覆盖 ≥ 需求的 80%", "d")

    st.write("")
    sec("覆盖对照", f"对照岗位：{demand_label}")
    left, right = st.columns([1.05, 1], gap="large")
    with left:
        st.plotly_chart(fig_gap(demand, avg_cov), **W, config={"displayModeBar": False})
    with right:
        gap_df = pd.DataFrame([{
            "能力维度": DIM_NAME[k],
            "岗位需求": demand[k],
            "课程覆盖": round(avg_cov[k] * 3, 2),
            "缺口": round(max(demand[k] - avg_cov[k] * 3, 0), 2),
            "覆盖来源": suggest_action(k, demand[k] - avg_cov[k] * 3, avg_cov[k] * 3),
        } for k, _ in gap_items])
        st.markdown(gap_table_html(gap_df, last_col="建议动作"), unsafe_allow_html=True)

    st.write("")
    sec("课程 × 能力 热力图", "颜色越深 = 这门课对该能力的支撑越强")
    st.plotly_chart(fig_heatmap(), **W, config={"displayModeBar": False})
    st.markdown('<div class="note">编码 0—3：0 未发现明确覆盖 / 1 间接涉及 / 2 有明确教学内容 / '
                '3 明确教学且含实践训练。横轴按学期排序，可直接看出“高年级才补的能力”是否存在断档。</div>',
                unsafe_allow_html=True)

    st.write("")
    left2, right2 = st.columns([1, 1], gap="large")
    with left2:
        sec("缺口与建议动作")
        rows = []
        for k, gap in gap_items:
            courses_here = [c["name"] for c in COURSES if c[k] >= 2]
            rows.append({"能力维度": DIM_NAME[k], "缺口": round(max(gap, 0), 2),
                         "现有课": len(courses_here),
                         "建议动作": suggest_action(k, gap, avg_cov[k] * 3)})
        st.dataframe(
            pd.DataFrame(rows), hide_index=True, height=310, **W,
            column_config={
                "能力维度": st.column_config.TextColumn(width="medium"),
                "缺口": st.column_config.NumberColumn(width="small", format="%.2f"),
                "现有课": st.column_config.NumberColumn(width="small"),
                "建议动作": st.column_config.TextColumn(width="medium"),
            })
    with right2:
        sec("逐学期应达到的水平", "按培养方案读到该学期")
        term_cov = [{
            "学期": label,
            "可覆盖能力数": sum(
                1 for k in DIM_KEYS
                if dim_coverage([c["name"] for c in COURSES if c["term"] <= t])[k] * 3 >= 1.5),
        } for t, label in TERM_LABELS.items()]
        st.dataframe(pd.DataFrame(term_cov), hide_index=True, height=310, **W)
        st.markdown('<div class="note" style="margin-top:6px">“可覆盖能力数”= 覆盖度 ≥ 1.5（3 分制）的维度个数，'
                    '用来观察能力是逐学期铺开，还是全部堆在最后两年。</div>', unsafe_allow_html=True)

    st.write("")
    sec("导出", "院系报告素材")
    exp = pd.DataFrame([{
        "能力维度": DIM_NAME[k], "岗位需求": demand[k],
        "专业平均覆盖": round(avg_cov[k] * 3, 2),
        "缺口": round(max(demand[k] - avg_cov[k] * 3, 0), 2),
    } for k in DIM_KEYS])
    c1, c2 = st.columns([1, 1.55], gap="large")
    with c1:
        st.download_button("⬇  下载覆盖对照表（CSV）",
                           data=exp.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"数途_院系覆盖对照_{date.today().isoformat()}.csv",
                           mime="text/csv", **W)
    with c2:
        st.markdown('<div class="note" style="padding-top:6px">本页不排名、不给专业打分，'
                    '只描述“课程供给”与“岗位需求”的对照关系；建议动作是启发式判断，'
                    '最终应由院系结合师资与学生反馈决定。</div>', unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# 页面 3：方法与数据
# ----------------------------------------------------------------------------
def page_method():
    hero(
        "METHOD · DATA · LIMITS",
        "方法与数据：每个数字都能被复算",
        "这一页回答三个问题：分数怎么算、数据从哪来、这套东西不能用来做什么。",
        ["唯一口径", "可追溯", "有局限声明"],
    )
    st.write("")

    sec("计算口径")
    st.markdown("对某一能力维度 *k*，先算课程覆盖度：")
    st.latex(r"cov_k=\frac{\sum_{c \in C_k} credits_c \times level_{c,k}}"
             r"{\sum_{c \in C_k} credits_c \times 3}")
    st.markdown("再按岗位需求加权，得到综合覆盖度：")
    st.latex(r"Score=\frac{\sum_{k=1}^{7} demand_k \times cov_k}{\sum_{k=1}^{7} demand_k}")
    st.markdown(
        f'<div class="note">· <b>level</b>：课程对能力的编码（0—3）。'
        f'<br>· <b>credits</b>：学分，作为权重——学分越高，贡献越大。'
        f'<br>· <b>C_k</b>：纳入计算的课程。当前口径为「覆盖该维度的课程」'
        f'（<code>{CONFIG["dimension_denominator"]}</code>），避免无关课程稀释分母；'
        f'计划书 7.3 原文为「全部纳入课程」，两种口径可在 <code>data.py</code> 的 '
        f'<code>CONFIG</code> 中切换。'
        f'<br>· <b>demand</b>：岗位需求等级（0—3），由岗位描述技能词频次与岗位类别重要性初判。'
        f'<br>· 所有「提升」都是同一公式重算的差值，所以永远不会出现“分项之和大于总分”。</div>',
        unsafe_allow_html=True)

    st.write("")
    sec("工作示例", "拿这三门课直接验算")
    demo = ["概率论", "数理统计", "机器学习"]
    cv = dim_coverage(demo)
    rows = []
    for k in DIM_KEYS:
        pool = [c["name"] for c in COURSES if c["name"] in demo and c[k] > 0]
        num = sum(COURSE_BY_NAME[n]["credits"] * COURSE_BY_NAME[n][k] for n in pool)
        den = sum(COURSE_BY_NAME[n]["credits"] for n in pool) * 3
        rows.append({"能力维度": DIM_NAME[k], "分子 Σ(学分×编码)": num,
                     "分母 Σ(学分)×3": den, "覆盖度": round(cv[k], 3)})
    st.caption(f"假设已修：{'、'.join(demo)}（共 {sum(COURSE_BY_NAME[c]['credits'] for c in demo):g} 学分）")
    st.dataframe(pd.DataFrame(rows), hide_index=True, height=300, **W,
                 column_config={"能力维度": st.column_config.TextColumn(width=150),
                                "分子 Σ(学分×编码)": st.column_config.NumberColumn(width=140),
                                "分母 Σ(学分)×3": st.column_config.NumberColumn(width=140),
                                "覆盖度": st.column_config.NumberColumn(width=110, format="%.3f")})

    st.write("")
    sec("课程库", f"{len(COURSES)} 门 · 每门都有判定依据")
    course_df = pd.DataFrame([{
        "课程": c["name"], "学期": c["term_label"], "学分": c["credits"], "类别": c["category"],
        **{DIM_NAME[k]: c[k] for k in DIM_KEYS},
    } for c in COURSES])
    st.dataframe(
        course_df, hide_index=True, height=400, **W,
        column_config={
            "课程": st.column_config.TextColumn(width=170),
            "学期": st.column_config.TextColumn(width=70),
            "学分": st.column_config.NumberColumn(width=56, format="%.1f"),
            "类别": st.column_config.TextColumn(width=80),
            **{DIM_NAME[k]: st.column_config.NumberColumn(width=66) for k in DIM_KEYS},
        })
    if st.toggle("显示每门课的编码判定依据（写进报告时可直接引用）", value=False):
        basis_df = pd.DataFrame([{"课程": c["name"], "判定依据": c["basis"]} for c in COURSES])
        st.dataframe(basis_df, hide_index=True, height=300, **W,
                     column_config={"课程": st.column_config.TextColumn(width=170),
                                    "判定依据": st.column_config.TextColumn(width=820)})
    st.markdown('<div class="note">课程信息取自公开培养方案与课程目录（示例整理版）；'
                '正式交付前应逐门核对学分与课程目标，并记录学校、版本与发布日期。</div>',
                unsafe_allow_html=True)

    st.write("")
    sec("岗位库", f"{len(JOBS)} 个 · 覆盖报告 4.8 的六个方向")
    job_df = pd.DataFrame([{
        "岗位": j["name"], "方向": j["direction"], "城市": j["city"], "学历": j["degree"],
        "月薪(k)": f"{j['salary'][0]}-{j['salary'][1]}",
        **{DIM_NAME[k]: j["demand"][k] for k in DIM_KEYS},
    } for j in JOBS])
    st.dataframe(
        job_df, hide_index=True, height=380, **W,
        column_config={
            "岗位": st.column_config.TextColumn(width=150),
            "方向": st.column_config.TextColumn(width=92),
            "城市": st.column_config.TextColumn(width=56),
            "学历": st.column_config.TextColumn(width=56),
            "月薪(k)": st.column_config.TextColumn(width=68),
            **{DIM_NAME[k]: st.column_config.NumberColumn(width=66) for k in DIM_KEYS},
        })
    if st.toggle("显示每个岗位的说明与数据口径", value=False):
        note_df = pd.DataFrame([{"岗位": j["name"], "方向": j["direction"], "说明": j["note"]}
                                for j in JOBS])
        st.dataframe(note_df, hide_index=True, height=300, **W,
                     column_config={"岗位": st.column_config.TextColumn(width=150),
                                    "方向": st.column_config.TextColumn(width=92),
                                    "说明": st.column_config.TextColumn(width=760)})
    st.markdown(f'<div class="warnbox">{DATA_NOTE}。薪资为 4.9 年薪区间折算的<b>估算值</b>，'
                f'不是招聘公告披露值；接入全量样本后，每个岗位还应显示来源链接、样本量与采集日期。</div>',
                unsafe_allow_html=True)

    st.write("")
    left, right = st.columns(2, gap="large")
    with left:
        sec("这套系统不能做什么")
        st.markdown(
            '<div class="note"><b>1. 不排名、不给专业打分。</b>输出的是“课程供给与岗位需求的对照”。<br>'
            '<b>2. 不预测个人就业结果。</b>覆盖度高不等于好找工作，反之亦然。<br>'
            '<b>3. 不以单一分数作为课程增删的唯一依据。</b><br>'
            '<b>4. 覆盖度 ≠ 胜任力。</b>它衡量的是课程大纲写了什么，不是学生真的学会了什么。<br>'
            '<b>5. 岗位编码是方法判断，不是客观事实。</b>目前未经双人独立编码与专家评阅。</div>',
            unsafe_allow_html=True)
    with right:
        sec("数据合规")
        st.markdown(
            '<div class="note">· 岗位数据只使用公开招聘公告，记录来源与采集日期，不绕过登录、付费墙或技术限制；<br>'
            '· 院系上传的「学号—课程」表属校内数据，须取得书面授权，仅用于本次分析，分析后按约定删除；<br>'
            '· 报告不包含姓名、学号等个人标识，聚合结果不指向任何个体；<br>'
            '· 客户名称与数据未经书面许可不用于宣传。</div>', unsafe_allow_html=True)

    st.write("")
    st.markdown(f'<div class="infobox">指标版本 <b>{VERSION}</b>　·　口径与数据都在 '
                f'<code>data.py</code>　·　课程与岗位可在该文件中直接替换</div>',
                unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# 侧栏与路由
# ----------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        '<div style="display:flex;align-items:center;gap:9px;margin-bottom:4px">'
        '<div style="width:30px;height:30px;border-radius:9px;'
        'background:linear-gradient(135deg,#1E3A8A,#0E7490);color:#fff;display:flex;'
        'align-items:center;justify-content:center;font-weight:700;font-size:15px">数</div>'
        '<div><div style="font-weight:700;font-size:14px;color:#0F172A">数途</div>'
        '<div style="font-size:10.5px;color:#94A3B8">课程 — 岗位匹配诊断</div></div></div>',
        unsafe_allow_html=True)
    st.write("")
    page = st.radio("导航", ["学生诊断", "院系诊断", "方法与数据"], label_visibility="collapsed")
    st.write("")
    st.markdown(f'<div class="note" style="border-top:1px solid #EEF1F6;padding-top:11px">'
                f'指标版本 <b>{VERSION}</b><br>{DATA_NOTE}</div>', unsafe_allow_html=True)
    st.write("")
    st.markdown('<div class="note" style="color:#94A3B8;font-size:10.5px">'
                '本工具输出仅为课程规划参考，不构成就业预测。</div>', unsafe_allow_html=True)

if page == "学生诊断":
    page_student()
elif page == "院系诊断":
    page_dept()
else:
    page_method()
