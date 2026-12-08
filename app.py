# -*- coding: utf-8 -*-
"""
数途 · 高校数学专业数据诊断平台
==================================
六大模块：数据驾驶舱 / 课程体系管理 / 就业岗位数据库 / 智能匹配诊断 / 诊断报告中心 / 数据管理中心

算法：c_i = Σ(学分×编码) / Σ(学分×3)；M_j = Σ w_ij · c_i
运行：streamlit run app.py
"""

from __future__ import annotations

from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import db
from data import STATS

from data import (
    CAT_COLOR, CAT_NAME, CATEGORIES, CONFIG, COURSES, COURSE_BY_NAME,
    COURSE_CATEGORIES, COURSE_ORDER, DATA_NOTE, DIM_KEYS, DIM_NAME, JOB_BY_ID, JOBS,
    PRESETS, SCHOOLS, SCHOOL_BY_ID, TERM_LABELS, VERSION, cat_demand,
    demand_weight, preset_courses, school_courses,
)

try:
    from packaging.version import Version
    _MODERN = Version(st.__version__) >= Version("1.49")
except Exception:  # noqa: BLE001
    _MODERN = False
W = {"width": "stretch"} if _MODERN else {"use_container_width": True}

st.set_page_config(page_title="数途 · 高校数学专业数据诊断平台", page_icon="🎓", layout="wide")
db.init_db()


def _password() -> str:
    import os
    try:
        if "password" in st.secrets:
            return str(st.secrets["password"])
    except Exception:  # noqa: BLE001
        pass
    return os.environ.get("SHUTU_PASSWORD", "shutu2026")


def _gate() -> None:
    if st.session_state.get("authed"):
        return
    st.markdown('<div style="height:14vh"></div>', unsafe_allow_html=True)
    c = st.columns([1, 1.1, 1])[1]
    with c:
        st.markdown('<div class="kpi" style="text-align:center;padding:26px 22px">'
                    '<div style="font-size:22px;font-weight:700;color:#142B48">数途</div>'
                    '<div class="note" style="margin-top:6px">高校数学专业数据诊断平台</div></div>',
                    unsafe_allow_html=True)
        pw = st.text_input("访问口令", type="password", placeholder="请输入访问口令",
                           label_visibility="collapsed")
        if st.button("进入系统", **W):
            if pw == _password():
                st.session_state["authed"] = True
                st.rerun()
            else:
                st.error("口令不正确")
    st.stop()


_gate()
for _j in db.list_jobs():
    if _j["id"] in JOB_BY_ID:
        JOB_BY_ID[_j["id"]]["demand"] = _j["demand"]

BLUE, DEEP = "#3978D5", "#142B48"

CSS = """
<style>
  .block-container { padding-top: 1.1rem; padding-bottom: 3rem; max-width: 1360px; }
  #MainMenu, footer { visibility: hidden; }
  header[data-testid="stHeader"] { background: transparent; height: 0; }
  [data-testid="stSidebarNav"], [data-testid="stAppDeployButton"], [data-testid="stDecoration"] { display:none; }
  html, body, .stApp, [class*="st-"]{
    font-family:"PingFang SC","Microsoft YaHei","Noto Sans SC",system-ui,sans-serif;
  }
  .stApp { background:#F5F7FA; }

  [data-testid="stSidebar"]{ background:#142B48; border-right:none; }
  [data-testid="stSidebar"] *{ color:#E6EDF7 !important; }
  [data-testid="stSidebar"] .block-container{ padding-top:1.2rem; }
  [data-testid="stSidebar"] [role="radiogroup"] label{
    padding:9px 12px; border-radius:9px; margin-bottom:2px; transition:background .15s;
  }
  [data-testid="stSidebar"] [role="radiogroup"] label:hover{ background:rgba(57,120,213,.18); }
  [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){
    background:#3978D5; box-shadow:0 2px 8px rgba(57,120,213,.35);
  }
  [data-testid="stSidebar"] [data-baseweb="select"] > div{
      background:rgba(255,255,255,.10) !important; border-color:rgba(255,255,255,.20) !important; }
  [data-testid="stSidebar"] [data-baseweb="select"] svg{ fill:#E6EDF7 !important; }
  [data-testid="stSidebar"] label{ font-size:12px; opacity:.8; }
  .brand{ display:flex; align-items:center; gap:10px; padding:2px 4px 14px;
          border-bottom:1px solid rgba(255,255,255,.10); margin-bottom:12px; }
  .brand .logo{ width:36px;height:36px;border-radius:10px;background:#3978D5;
                display:flex;align-items:center;justify-content:center;font-size:18px; }
  .brand .t1{ font-size:16px;font-weight:700;letter-spacing:.5px; }
  .brand .t2{ font-size:10.5px;opacity:.65;margin-top:2px; }

  .topbar{ display:flex; align-items:center; justify-content:space-between;
           background:#fff; border:1px solid #E6EAF2; border-radius:12px;
           padding:10px 16px; margin-bottom:14px; box-shadow:0 1px 2px rgba(16,24,40,.04); }
  .topbar .chip{ background:#EEF3FB; color:#2C5FA8; border-radius:6px; padding:3px 10px;
                 font-size:12px; margin-right:8px; }
  .topbar .right{ font-size:12px; color:#94A3B8; }

  .card{ background:#fff;border:1px solid #E6EAF2;border-radius:12px;padding:14px 16px;
         box-shadow:0 1px 3px rgba(16,24,40,.05); height:100%; }
  .card h4{ margin:0 0 8px; font-size:13.5px; color:#0F172A; font-weight:700;
            display:flex; justify-content:space-between; align-items:center; }
  .card h4 span{ font-size:11.5px; color:#94A3B8; font-weight:400; }

  .kpi{ background:#fff;border:1px solid #E6EAF2;border-radius:12px;padding:14px 16px;
        box-shadow:0 1px 3px rgba(16,24,40,.05); position:relative; }
  .kpi .lbl{ font-size:12.5px;color:#64748B; }
  .kpi .val{ font-size:27px;font-weight:700;color:#142B48;line-height:1.15;margin-top:3px;
             font-variant-numeric:tabular-nums; }
  .kpi .val small{ font-size:12.5px;color:#94A3B8;font-weight:600;margin-left:3px; }
  .kpi .sub{ font-size:11.5px;color:#94A3B8;margin-top:4px; }
  .kpi .ico{ position:absolute; right:14px; top:13px; width:32px;height:32px;border-radius:9px;
             display:flex;align-items:center;justify-content:center;font-size:16px;background:#EEF3FB; }

  .sec{ display:flex;align-items:center;gap:8px;margin:2px 0 10px; }
  .sec i{ width:3px;height:14px;background:#3978D5;border-radius:2px;display:block; }
  .sec span{ font-size:14.5px;font-weight:700;color:#142B48; }
  .sec em{ font-style:normal;font-size:11.5px;color:#94A3B8; }

  table.dt{ width:100%;border-collapse:separate;border-spacing:0;font-size:12px;
            background:#fff;border:1px solid #E6EAF2;border-radius:10px;overflow:hidden; }
  table.dt th{ background:#F4F7FC;color:#475569;font-weight:600;font-size:11.5px;
               padding:7px 9px;text-align:left;border-bottom:1px solid #E6EAF2; }
  table.dt td{ padding:6px 9px;border-bottom:1px solid #F1F5F9;vertical-align:middle; }
  table.dt tr:last-child td{ border-bottom:none; }
  table.dt td.c{ text-align:center; }
  .cellbar{ display:inline-block;height:6px;border-radius:99px;background:#3978D5;
            vertical-align:middle;margin-right:6px; }
  .tag{ display:inline-block;padding:2px 9px;border-radius:99px;font-size:10.5px;
        background:#EEF3FB;color:#2C5FA8; }
  .note{ font-size:11.5px;color:#64748B;line-height:1.7; }
  .infobox{ background:#EEF3FB;border:1px solid #CFE0F5;border-radius:10px;padding:10px 14px;
            font-size:12px;color:#2C5FA8;line-height:1.7; }
  .warnbox{ background:#FFF8EC;border:1px solid #FBE2BF;border-radius:10px;padding:10px 14px;
            font-size:12px;color:#8A5A15;line-height:1.7; }
  .okbox{ background:#F0F9F2;border:1px solid #CBE7D3;border-radius:10px;padding:10px 14px;
          font-size:12px;color:#2F6B41;line-height:1.7; }
  .concl{ font-size:12.5px;color:#334155;line-height:1.9; }
  .concl b{ color:#142B48; }
  .stButton>button,.stDownloadButton>button{ border-radius:8px;border:1px solid #D7DFEA;
      font-size:12.5px;font-weight:600;padding:.4rem .8rem;background:#fff;color:#142B48; }
  .stButton>button:hover,.stDownloadButton>button:hover{ border-color:#3978D5;color:#3978D5; }
  div[data-testid="stDataFrame"]{ border-radius:10px;overflow:hidden;border:1px solid #E6EAF2; }
  div[data-testid="stPlotlyChart"]{ background:#fff;border:1px solid #E6EAF2;border-radius:10px;
      padding:4px 6px 2px; box-shadow:0 1px 3px rgba(16,24,40,.05); }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------- 引擎
def dim_coverage(selected: list[str]) -> dict[str, float]:
    sel = [COURSE_BY_NAME[n] for n in selected if n in COURSE_BY_NAME]
    out: dict[str, float] = {}
    for k in DIM_KEYS:
        pool = ([c for c in sel if c[k] > 0]
                if CONFIG["dimension_denominator"] == "related" else sel)
        denom = sum(c["credits"] for c in pool) * 3
        num = sum(c["credits"] * c[k] for c in sel)
        out[k] = num / denom if denom else 0.0
    return out


def match_score(cov: dict[str, float], demand: dict) -> float:
    w = demand_weight(demand)
    return sum(w[k] * cov[k] for k in DIM_KEYS)


def course_match(course: dict, demand: dict) -> float:
    w = demand_weight(demand)
    return sum(w[k] * (course[k] / 3) for k in DIM_KEYS)


def gap_table(selected: list[str], cov: dict[str, float], demand: dict) -> pd.DataFrame:
    rows = []
    for k in DIM_KEYS:
        basis = sorted([n for n in selected if COURSE_BY_NAME[n][k] > 0],
                       key=lambda n: -COURSE_BY_NAME[n][k])[:2]
        cover3 = round(cov[k] * 3, 2)
        rows.append({"能力维度": DIM_NAME[k], "岗位需求": demand[k], "课程覆盖": cover3,
                     "缺口": max(round(demand[k] - cover3, 2), 0.0),
                     "覆盖来源": "、".join(basis) if basis else "暂无课程覆盖"})
    return pd.DataFrame(rows).sort_values(["缺口", "岗位需求"], ascending=False).reset_index(drop=True)


def _delta(selected: list[str], course: str, demand: dict) -> float:
    return (match_score(dim_coverage(selected + [course]), demand)
            - match_score(dim_coverage(selected), demand))


def plan_path(selected: list[str], demand: dict, start_term: int) -> tuple[list[dict], float]:
    cap = CONFIG["max_courses_per_term"]
    chosen = list(selected)
    rows: list[dict] = []
    for t in range(start_term, 9):
        pool = [c["name"] for c in COURSES
                if c["name"] not in chosen and max(c["term"], start_term) == t]
        pool.sort(key=lambda n: -_delta(chosen, n, demand))
        for name in pool[:cap]:
            before = match_score(dim_coverage(chosen), demand)
            chosen.append(name)
            after = match_score(dim_coverage(chosen), demand)
            if after - before <= 1e-6:
                continue
            fixed = [DIM_NAME[k] for k in DIM_KEYS if COURSE_BY_NAME[name][k] > 0 and demand[k] > 0]
            rows.append({"学期": TERM_LABELS[t], "课程": name,
                         "学分": COURSE_BY_NAME[name]["credits"],
                         "提升": round((after - before) * 100, 1),
                         "累计": round(after * 100, 1),
                         "补齐的能力": "、".join(fixed) if fixed else "—"})
    return rows, match_score(dim_coverage(chosen), demand)


# ---------------------------------------------------------------- 图表
PLOT_FONT = dict(family="PingFang SC, Microsoft YaHei, sans-serif", size=11, color="#334155")


def fig_donut(labels, values, colors, center) -> go.Figure:
    fig = go.Figure(go.Pie(labels=labels, values=values, hole=.62, sort=False,
                           marker=dict(colors=colors, line=dict(color="#fff", width=2)),
                           textinfo="none", hovertemplate="%{label}：%{value}<extra></extra>"))
    fig.add_annotation(text=center, showarrow=False, font=dict(size=17, color="#142B48"))
    fig.update_layout(height=190, margin=dict(l=2, r=2, t=2, b=2), showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)", font=PLOT_FONT)
    return fig


def fig_cat_demand() -> go.Figure:
    fig = go.Figure()
    for cid, cname, color, _ in CATEGORIES:
        d = cat_demand(cid)
        fig.add_trace(go.Bar(x=[DIM_NAME[k] for k in DIM_KEYS], y=[round(d[k], 2) for k in DIM_KEYS],
                             name=cname, marker_color=color,
                             hovertemplate="%{x} · " + cname + " %{y:.2f}<extra></extra>"))
    fig.update_layout(barmode="group", height=250, margin=dict(l=2, r=2, t=8, b=62),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=PLOT_FONT,
                      yaxis=dict(range=[0, 3], gridcolor="#EEF1F6"),
                      xaxis=dict(tickfont=dict(size=9.5)),
                      legend=dict(orientation="h", y=-0.28, x=0, font=dict(size=9)))
    return fig


def fig_radar(cov: dict[str, float], demand: dict) -> go.Figure:
    labels = [DIM_NAME[k] for k in DIM_KEYS]
    need = [float(demand[k]) for k in DIM_KEYS]
    have = [round(cov[k] * 3, 2) for k in DIM_KEYS]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=need + [need[0]], theta=labels + [labels[0]], fill="toself",
                                  name="岗位需求", line=dict(color=DEEP, width=1.6),
                                  fillcolor="rgba(20,43,72,.07)"))
    fig.add_trace(go.Scatterpolar(r=have + [have[0]], theta=labels + [labels[0]], fill="toself",
                                  name="课程覆盖", line=dict(color=BLUE, width=2),
                                  fillcolor="rgba(57,120,213,.20)"))
    fig.update_layout(height=290, margin=dict(l=58, r=58, t=12, b=24),
                      paper_bgcolor="rgba(0,0,0,0)", font=PLOT_FONT,
                      polar=dict(bgcolor="rgba(0,0,0,0)",
                                 radialaxis=dict(range=[0, 3], tickvals=[1, 2, 3],
                                                 tickfont=dict(size=8.5, color="#B0B8C8"),
                                                 gridcolor="#EDF1F7", showline=False),
                                 angularaxis=dict(gridcolor="#EDF1F7",
                                                  tickfont=dict(size=9.5, color="#334155"))),
                      legend=dict(orientation="h", y=-0.10, x=.5, xanchor="center",
                                  font=dict(size=9.5)))
    return fig


# ---------------------------------------------------------------- 组件
def sec(title: str, hint: str = ""):
    st.markdown(f'<div class="sec"><i></i><span>{title}</span><em>{hint}</em></div>',
                unsafe_allow_html=True)


def kpi(label, value, suffix, sub, icon="📘"):
    st.markdown(f'<div class="kpi"><div class="ico">{icon}</div><div class="lbl">{label}</div>'
                f'<div class="val">{value}<small>{suffix}</small></div>'
                f'<div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def card_open(title, hint=""):
    st.markdown(f'<div class="card"><h4>{title}<span>{hint}</span></h4>', unsafe_allow_html=True)


def card_close():
    st.markdown("</div>", unsafe_allow_html=True)


def topbar(subtitle=""):
    sch = SCHOOL_BY_ID.get(st.session_state.get("school_id", "bit"), SCHOOLS[0])
    st.markdown(
        f'<div class="topbar"><div><span class="chip">{sch["name"]}</span>'
        f'<span class="chip">{sch["major"]}</span>'
        f'<span style="font-size:12.5px;color:#64748B">{subtitle}</span></div>'
        f'<div class="right">数据更新 {date.today().isoformat()}　｜　指标版本 {VERSION}</div></div>',
        unsafe_allow_html=True)


def matrix_html(rows: list[str]) -> str:
    head = "".join(f"<th class='c'>{CAT_NAME[c]}</th>" for c, *_ in CATEGORIES)
    body = []
    for name in rows:
        c = COURSE_BY_NAME[name]
        cells = []
        for cid, *_ in CATEGORIES:
            v = course_match(c, cat_demand(cid))
            cells.append(f'<td class="c" style="background:rgba(57,120,213,{0.10 + 0.80 * v:.2f});'
                         f'color:{"#fff" if v > .55 else "#142B48"}">{v:.2f}</td>')
        body.append(f'<tr><td style="font-size:11.5px">{c["term_label"]} · {name}</td>'
                    f'{"".join(cells)}</tr>')
    return (f'<table class="dt"><thead><tr><th>课程</th>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table>')


def donut_legend(items) -> str:
    total = sum(v for _, v, _ in items) or 1
    rows = "".join(
        f'<tr><td style="width:14px"><span style="display:inline-block;width:9px;height:9px;'
        f'border-radius:2px;background:{col}"></span></td>'
        f'<td style="font-size:11.5px">{name}</td>'
        f'<td class="c" style="font-size:11.5px;color:#64748B">{v}</td>'
        f'<td class="c" style="font-size:11px;color:#94A3B8">{v / total * 100:.1f}%</td></tr>'
        for name, v, col in items)
    return (f'<table class="dt" style="border:none;margin-top:0"><tbody>{rows}</tbody></table>')


# ---------------------------------------------------------------- 1 驾驶舱
def page_dashboard():
    topbar("数据驾驶舱")

    sel = st.session_state.get("courses") or preset_courses(6)
    cov = dim_coverage(sel)
    dept_demand = {k: sum(cat_demand(c)[k] for c, *_ in CATEGORIES) / len(CATEGORIES)
                   for k in DIM_KEYS}
    overall = match_score(cov, dept_demand)
    ok = sum(1 for c, *_ in CATEGORIES if match_score(cov, cat_demand(c)) >= .6)

    c1, c2, c3, c4 = st.columns(4, gap="small")
    with c1:
        kpi("课程总数", f"{len(COURSES)}", "门", f"{len(COURSE_CATEGORIES)} 个类别", "🎓")
    with c2:
        kpi("岗位样本", f"{len(JOBS)}", "个", f"{len(CATEGORIES)} 个方向", "💼")
    with c3:
        kpi("技能标签", f"{len(DIM_KEYS)}", "个", "数学 → 统计 → 编程 → 业务", "🧩")
    with c4:
        kpi("岗位匹配度", f"{overall * 100:.1f}", "%", f"{ok}/{len(CATEGORIES)} 个方向 ≥60%", "📊")

    st.write("")
    col1, col2, col3 = st.columns([1, 1, 1.3], gap="small")
    with col1:
        sec("岗位需求分布", "按方向")
        st.plotly_chart(fig_donut([CAT_NAME[c] for c, *_ in CATEGORIES],
                                  [sum(1 for j in JOBS if j["cat"] == c) for c, *_ in CATEGORIES],
                                  [CAT_COLOR[c] for c, *_ in CATEGORIES], f"{len(JOBS)} 个"),
                        **W, config={"displayModeBar": False})
        st.markdown(donut_legend([(CAT_NAME[c], sum(1 for j in JOBS if j["cat"] == c),
                                   CAT_COLOR[c]) for c, *_ in CATEGORIES]), unsafe_allow_html=True)
    with col2:
        sec("课程类别分布", f"{len(COURSES)} 门")
        cnt = [sum(1 for c in COURSES if c["category"] == cat) for cat in COURSE_CATEGORIES]
        st.plotly_chart(fig_donut(COURSE_CATEGORIES, cnt,
                                  ["#3978D5", "#1FA8A8", "#7C6BD6", "#E0954A", "#5B8C5A"],
                                  f"{len(COURSES)} 门"), **W, config={"displayModeBar": False})
        st.markdown(donut_legend([(cat, sum(1 for c in COURSES if c["category"] == cat), col)
                                  for cat, col in zip(COURSE_CATEGORIES,
                                  ["#3978D5", "#1FA8A8", "#7C6BD6", "#E0954A", "#5B8C5A"])]),
                    unsafe_allow_html=True)
    with col3:
        sec("各方向能力需求", "0—3 分制")
        st.plotly_chart(fig_cat_demand(), **W, config={"displayModeBar": False})

    st.write("")
    left, mid, right = st.columns([1.4, 1, 1], gap="small")
    with left:
        sec("课程 × 岗位匹配矩阵", "M = Σ w·c")
        top = sorted(COURSE_ORDER, key=lambda n: -course_match(COURSE_BY_NAME[n], dept_demand))[:8]
        st.markdown(matrix_html(top), unsafe_allow_html=True)
        st.markdown('<div class="note" style="margin-top:6px">颜色越深 = 这门课对该方向技能需求的贡献越大。</div>',
                    unsafe_allow_html=True)
    with mid:
        sec("专业能力雷达", "覆盖 vs 需求")
        st.plotly_chart(fig_radar(cov, dept_demand), **W, config={"displayModeBar": False})
    with right:
        sec("诊断结论", "自动生成")
        gaps = gap_table(sel, cov, dept_demand)
        best = gaps.sort_values("缺口").iloc[0]
        worst = gaps.iloc[0]
        st.markdown(
            f'<div class="concl">'
            f'✔ 课程体系与岗位需求整体匹配度 <b>{overall * 100:.1f}%</b>，'
            f'{"处于良好水平" if overall >= .7 else "仍有提升空间"}。<br>'
            f'✔ 覆盖最充分的是 <b>{best["能力维度"]}</b>（{best["课程覆盖"]:.1f}/3）；'
            f'最薄弱的是 <b>{worst["能力维度"]}</b>（缺口 {worst["缺口"]:.2f}）。<br>'
            f'✔ 建议优先补强 <b>{worst["能力维度"]}</b>：'
            f'{"新增课程或模块" if worst["课程覆盖"] < 1 else "强化实践环节"}。</div>',
            unsafe_allow_html=True)
        st.write("")
        st.caption("完整报告请到「诊断报告中心」生成并下载。")


# ---------------------------------------------------------------- 2 课程管理
def page_courses():
    topbar("课程体系管理")
    sec("课程库", f"{len(COURSES)} 门 · 可编辑")

    df = pd.DataFrame([{
        "学期序": c["term"], "课程名称": c["name"], "课程类别": c["category"],
        "学分": c["credits"], "核心知识点": c["knowledge"], "学期": c["term_label"],
        "判定依据": c.get("basis", ""),
        **{DIM_NAME[k]: c[k] for k in DIM_KEYS},
    } for c in COURSES])

    up = st.file_uploader("Excel / CSV 批量导入（列名与下表一致，含「课程名称」「学期序」）",
                          type=["csv", "xlsx"], label_visibility="collapsed")
    if up is not None:
        try:
            new = pd.read_excel(up) if up.name.endswith("xlsx") else pd.read_csv(up)
            new.columns = [str(c).strip() for c in new.columns]
            if "课程名称" not in new.columns:
                st.error("缺少「课程名称」列，无法导入。")
            else:
                st.success(f"已读取 {len(new)} 行、{len(new.columns)} 列。")
                with st.expander("查看导入内容"):
                    st.dataframe(new.head(15), **W)
                if st.button(f"📥 导入到本校（覆盖现有 {len(COURSES)} 门）", **W):
                    n = db.replace_courses(st.session_state["school_id"], new)
                    st.success(f"已导入 {n} 门课程到本校。")
                    st.rerun()
        except Exception as exc:  # noqa: BLE001
            st.error(f"读取失败：{exc}")

    edited = st.data_editor(
        df, num_rows="dynamic", hide_index=True, height=420, **W,
        column_config={
            "学期序": st.column_config.NumberColumn("学期序", min_value=1, max_value=8, step=1, width=68),
            "课程名称": st.column_config.TextColumn(width=165),
            "课程类别": st.column_config.SelectboxColumn(options=COURSE_CATEGORIES, width=105),
            "学分": st.column_config.NumberColumn(min_value=.5, max_value=12, step=.5, width=65),
            "核心知识点": st.column_config.TextColumn(width=170),
            "学期": st.column_config.TextColumn(width=68, disabled=True),
            "判定依据": st.column_config.TextColumn(width=200),
            **{DIM_NAME[k]: st.column_config.NumberColumn(min_value=0, max_value=3, step=1, width=58)
               for k in DIM_KEYS},
        })
    st.caption("能力编码 0—3：0 未发现覆盖 / 1 间接涉及 / 2 有明确教学内容 / 3 明确教学且含实践训练。"
               "学期序 1—8 对应大一上到大四下。改完点下面的「保存到数据库」才会生效。")

    s1, s2, s3 = st.columns([1, 1, 2], gap="small")
    with s1:
        if st.button("💾 保存到数据库", **W):
            n = db.replace_courses(st.session_state["school_id"], edited)
            st.success(f"已保存 {n} 门课程")
            st.rerun()
    with s2:
        if st.button("↺ 放弃修改", **W):
            st.rerun()
    with s3:
        st.markdown(f'<div class="note" style="padding-top:8px">当前库中 {len(COURSES)} 门 · '
                    f'表格中 {len(edited)} 行 · 未保存的改动刷新即丢失</div>', unsafe_allow_html=True)

    a, b, c = st.columns([1, 1, 2], gap="small")
    with a:
        st.download_button("⬇ 导出课程库", df.to_csv(index=False).encode("utf-8-sig"),
                           file_name="课程库.csv", mime="text/csv", **W)
    with c:
        st.markdown(f'<div class="note" style="padding-top:8px">共 {len(df)} 门 · '
                    f'{df["学分"].sum():.1f} 学分 · 覆盖 {df["课程类别"].nunique()} 个类别</div>',
                    unsafe_allow_html=True)


# ---------------------------------------------------------------- 3 岗位库
def page_jobs():
    topbar("就业岗位数据库")
    sec("岗位库", f"{len(JOBS)} 个 · {len(CATEGORIES)} 类方向")

    cols = st.columns(len(CATEGORIES))
    for col, (cid, cname, color, desc) in zip(cols, CATEGORIES):
        with col:
            n = sum(1 for j in JOBS if j["cat"] == cid)
            st.markdown(f'<div class="kpi" style="border-top:3px solid {color}">'
                        f'<div class="lbl">{cname}</div><div class="val">{n}<small>个</small></div>'
                        f'<div class="sub">{desc}</div></div>', unsafe_allow_html=True)

    st.write("")
    body = []
    for j in JOBS:
        w = demand_weight(j["demand"])
        top = sorted(w.items(), key=lambda x: -x[1])[:3]
        skills = "、".join(f"{DIM_NAME[k]} {v * 100:.0f}%" for k, v in top if v > 0)
        body.append(
            f'<tr><td><b>{j["name"]}</b></td>'
            f'<td><span class="tag" style="background:{CAT_COLOR[j["cat"]]}1f;color:{CAT_COLOR[j["cat"]]}">'
            f'{CAT_NAME[j["cat"]]}</span></td>'
            f'<td class="c">{j["city"]}</td><td class="c">{j["degree"]}</td>'
            f'<td class="c">{j["salary"][0]}–{j["salary"][1]}k</td>'
            f'<td style="font-size:11px;color:#475569">{skills}</td></tr>')
    st.markdown('<table class="dt"><thead><tr><th>岗位</th><th>方向</th><th class="c">城市</th>'
                '<th class="c">学历</th><th class="c">月薪估算</th><th>核心技能（权重）</th>'
                f'</tr></thead><tbody>{"".join(body)}</tbody></table>', unsafe_allow_html=True)

    st.write("")
    # —— 真实样本统计（来自 3855 条岗位明细）
    if STATS:
        sec("真实样本统计", f"{STATS['total']['n_posts']} 条岗位 · {STATS['total']['n_hires']} 人 · "
                            f"{STATS['date_from']} 至 {STATS['date_to']}")
        rows = []
        for cid, cname, _c, _d in CATEGORIES:
            st_dir = STATS["by_dir"].get(cname)
            if not st_dir:
                continue
            rows.append({
                "方向": cname, "岗位数": st_dir["n_posts"], "招聘人数": st_dir["n_hires"],
                "城市分布": "、".join(f"{k}{v}" for k, v in list(st_dir["cities"].items())[:3]),
                "学历分布": "、".join(f"{k}{v}" for k, v in list(st_dir["degrees"].items())[:3]),
                "代表单位": "、".join(st_dir["units"][:2]),
            })
        st.dataframe(pd.DataFrame(rows), hide_index=True, height=250, **W,
                     column_config={"方向": st.column_config.TextColumn(width=110),
                                    "岗位数": st.column_config.NumberColumn(width=80),
                                    "招聘人数": st.column_config.NumberColumn(width=85),
                                    "城市分布": st.column_config.TextColumn(width=170),
                                    "学历分布": st.column_config.TextColumn(width=180),
                                    "代表单位": st.column_config.TextColumn(width=260)})
        st.caption(f"数据来源：{STATS['source']}。完整明细含来源链接与发布日期，可在「数据管理中心」导出。")

    # —— 岗位能力需求编辑
    with st.expander("编辑岗位能力需求（0—3 级，保存后对全站生效）"):
        jdf = pd.DataFrame([{"岗位": j["name"], **{DIM_NAME[k]: j["demand"][k] for k in DIM_KEYS}}
                            for j in JOBS])
        jed = st.data_editor(jdf, hide_index=True, **W,
                             column_config={"岗位": st.column_config.TextColumn(width=200, disabled=True),
                                            **{DIM_NAME[k]: st.column_config.NumberColumn(
                                                min_value=0, max_value=3, step=1, width=64)
                                               for k in DIM_KEYS}})
        if st.button("💾 保存岗位能力需求", **W):
            payload = {r["岗位"]: {k: int(r[DIM_NAME[k]]) for k in DIM_KEYS} for _, r in jed.iterrows()}
            db.update_job_demands(payload)
            for j in JOBS:
                if j["name"] in payload:
                    j["demand"] = payload[j["name"]]
            st.success(f"已更新 {len(payload)} 个岗位")
            st.rerun()

    left, right = st.columns([1, 1], gap="small")
    with left:
        sec("技能权重明细", "全部岗位平均")
        base = {k: sum(j["demand"][k] for j in JOBS) / len(JOBS) for k in DIM_KEYS}
        w = demand_weight(base)
        bars = "".join(
            f'<tr><td style="width:26%">{DIM_NAME[k]}</td><td style="width:54%">'
            f'<span class="cellbar" style="width:{w[k] * 100:.0f}%"></span></td>'
            f'<td class="c">{w[k] * 100:.1f}%</td></tr>' for k in DIM_KEYS)
        st.markdown(f'<table class="dt" style="border:none"><tbody>{bars}</tbody></table>',
                    unsafe_allow_html=True)
    with right:
        sec("数据口径", "写进报告时可直接引用")
        st.markdown('<div class="note">· 技能权重由岗位描述中的技能词频次与岗位类别重要性初判，'
                    '归一化后用于 M<sub>j</sub> = Σ w·c。<br>'
                    '· 薪资为按行业门类折算的估算区间，不是招聘公告披露值。<br>'
                    f'· {DATA_NOTE}。</div>', unsafe_allow_html=True)
        st.write("")
        st.download_button("⬇ 导出岗位库",
                           pd.DataFrame([{"岗位": j["name"], "方向": CAT_NAME[j["cat"]],
                                          "城市": j["city"], "学历": j["degree"],
                                          **{DIM_NAME[k]: j["demand"][k] for k in DIM_KEYS}}
                                         for j in JOBS]).to_csv(index=False).encode("utf-8-sig"),
                           file_name="岗位库.csv", mime="text/csv", **W)


# ---------------------------------------------------------------- 4 匹配诊断
def page_match():
    topbar("智能匹配诊断")
    sec("学生个体诊断", "选课 → 选岗 → 看结果")

    if "courses" not in st.session_state:
        st.session_state["courses"] = preset_courses(5)

    left, right = st.columns([1.25, 1], gap="small")
    with left:
        cols = st.columns(4)
        for col, (label, term) in zip(cols, PRESETS.items()):
            with col:
                if st.button(label, key=f"p{term}", **W):
                    st.session_state["courses"] = preset_courses(term)
                    st.rerun()
        sel = st.multiselect("已修课程", COURSE_ORDER, key="courses",
                             format_func=lambda n: f"{COURSE_BY_NAME[n]['term_label']} · {n}",
                             label_visibility="collapsed", placeholder="搜索或选择课程…")
        tc = sum(COURSE_BY_NAME[n]["credits"] for n in sel)
        last = max([COURSE_BY_NAME[n]["term"] for n in sel], default=0)
        st.markdown(f'<div class="note">已选 <b>{len(sel)}</b> 门 · <b>{tc:g}</b> 学分 · '
                    f'最近学期 <b>{TERM_LABELS.get(last, "—")}</b></div>', unsafe_allow_html=True)
    with right:
        job_name = st.selectbox("目标岗位", [j["name"] for j in JOBS])
        job = next(j for j in JOBS if j["name"] == job_name)
        st.markdown(f'<div class="card" style="padding:11px 13px">'
                    f'<span class="tag" style="background:{CAT_COLOR[job["cat"]]}1f;'
                    f'color:{CAT_COLOR[job["cat"]]}">{CAT_NAME[job["cat"]]}</span> '
                    f'<span class="tag">{job["city"]}</span> <span class="tag">{job["degree"]}</span>'
                    f'<div class="note" style="margin-top:7px">月薪估算 <b>{job["salary"][0]}–'
                    f'{job["salary"][1]}k</b><br>{job["note"]}</div></div>', unsafe_allow_html=True)

    if not sel:
        st.markdown('<div class="warnbox">先选几门课，或点上面的学期按钮一键预填。</div>',
                    unsafe_allow_html=True)
        return

    demand = job["demand"]
    cov = dim_coverage(sel)
    score = match_score(cov, demand)
    gaps = gap_table(sel, cov, demand)

    st.write("")
    c1, c2, c3, c4 = st.columns(4, gap="small")
    with c1:
        kpi("岗位匹配度", f"{score * 100:.1f}", "%", job["name"], "🎯")
    with c2:
        kpi("明显缺口", f"{int((gaps['缺口'] > .5).sum())}", "项", "缺口 > 0.5", "⚠️")
    with c3:
        best = gaps.sort_values("缺口").iloc[0]
        kpi("覆盖最好", f"{best['课程覆盖']:.1f}", "/ 3", best["能力维度"], "✅")
    with c4:
        kpi("已修学分", f"{tc:g}", "", f"{len(sel)} 门课程", "📚")

    st.write("")
    l2, r2 = st.columns([1, 1.1], gap="small")
    with l2:
        sec("能力雷达", "深蓝=需求，蓝=覆盖")
        st.plotly_chart(fig_radar(cov, demand), **W, config={"displayModeBar": False})
    with r2:
        sec("缺口清单", "按缺口排序")
        rows = []
        for _, r in gaps.iterrows():
            gap = r["缺口"]
            color = "#2F6B41" if gap <= .5 else ("#B26A00" if gap <= 1.2 else "#B03A2E")
            rows.append(
                f'<tr><td>{r["能力维度"]}</td><td class="c">{r["岗位需求"]:.0f}</td>'
                f'<td><span class="cellbar" style="width:{min(r["课程覆盖"] / 3 * 100, 100):.0f}%">'
                f'</span>{r["课程覆盖"]:.2f}</td>'
                f'<td class="c" style="color:{color};font-weight:700">{gap:.2f}</td>'
                f'<td style="font-size:10.5px;color:#94A3B8">{r["覆盖来源"]}</td></tr>')
        st.markdown('<table class="dt"><thead><tr><th>能力维度</th><th class="c">需求</th><th>覆盖</th>'
                    '<th class="c">缺口</th><th>覆盖来源</th></tr></thead>'
                    f'<tbody>{"".join(rows)}</tbody></table>', unsafe_allow_html=True)

    start = min(last + 1, 8)
    path, final = (plan_path(sel, demand, start) if last < 8 else ([], score))
    st.write("")
    sec("补修路径", f"从 {TERM_LABELS[start]} 开始，每学期最多 {CONFIG['max_courses_per_term']} 门")
    if not path:
        st.markdown('<div class="okbox">缺口已经很小，把精力放到实践与项目经历上。</div>',
                    unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="infobox">建议补修 <b>{len(path)}</b> 门，修完后匹配度 '
                    f'<b>{score * 100:.1f}% → {final * 100:.1f}%</b>'
                    f'（+{(final - score) * 100:.1f} 个百分点，已扣除课程重合）。</div>',
                    unsafe_allow_html=True)
        st.write("")
        body = "".join(
            f'<tr><td class="c">{r["学期"]}</td><td><b>{r["课程"]}</b></td>'
            f'<td class="c">{r["学分"]:g}</td>'
            f'<td class="c" style="color:#2F6B41">+{r["提升"]:.1f}</td>'
            f'<td class="c">{r["累计"]:.1f}%</td>'
            f'<td style="font-size:10.5px;color:#94A3B8">{r["补齐的能力"]}</td></tr>'
            for r in path)
        st.markdown('<table class="dt"><thead><tr><th class="c">学期</th><th>课程</th>'
                    '<th class="c">学分</th><th class="c">提升</th><th class="c">累计</th>'
                    f'<th>补齐的能力</th></tr></thead><tbody>{body}</tbody></table>',
                    unsafe_allow_html=True)


# ---------------------------------------------------------------- 5 报告中心
def page_report():
    topbar("诊断报告中心")
    sec("生成诊断报告", "选范围 → 自动汇总 → 导出")

    sel = st.session_state.get("courses") or preset_courses(6)
    scope = st.radio("报告范围", ["单个岗位", "全部岗位方向"], horizontal=True)
    if scope == "单个岗位":
        job_name = st.selectbox("选择岗位", [j["name"] for j in JOBS])
        job = next(j for j in JOBS if j["name"] == job_name)
        demand, title = job["demand"], f"{job['name']}（{CAT_NAME[job['cat']]}）"
    else:
        demand = {k: sum(cat_demand(c)[k] for c, *_ in CATEGORIES) / len(CATEGORIES) for k in DIM_KEYS}
        title = "全部岗位方向平均"

    cov = dim_coverage(sel)
    score = match_score(cov, demand)
    gaps = gap_table(sel, cov, demand)
    last = max([COURSE_BY_NAME[n]["term"] for n in sel], default=5)
    path, final = plan_path(sel, demand, min(last + 1, 8))

    c1, c2, c3 = st.columns(3, gap="small")
    with c1:
        kpi("报告范围", title, "", f"{len(sel)} 门课程参与分析", "📋")
    with c2:
        kpi("当前匹配度", f"{score * 100:.1f}", "%", "课程体系 vs 岗位需求", "🎯")
    with c3:
        kpi("补修后预计", f"{final * 100:.1f}", "%", f"{len(path)} 门建议课程", "📈")

    st.write("")
    left, right = st.columns([1.25, 1], gap="small")
    with left:
        sec("报告预览", "能力缺口（前 6 项）")
        rows = "".join(f'<tr><td>{r["能力维度"]}</td><td class="c">{r["岗位需求"]:.0f}</td>'
                       f'<td class="c">{r["课程覆盖"]:.2f}</td><td class="c">{r["缺口"]:.2f}</td></tr>'
                       for _, r in gaps.head(6).iterrows())
        st.markdown('<table class="dt"><thead><tr><th>能力维度</th><th class="c">需求</th>'
                    '<th class="c">覆盖</th><th class="c">缺口</th></tr></thead>'
                    f'<tbody>{rows}</tbody></table>', unsafe_allow_html=True)
    with right:
        sec("报告目录", "含方法说明")
        st.markdown('<div class="note">一、已修课程清单<br>二、能力覆盖与缺口<br>'
                    '三、补修路径（按学期）<br>四、方法与局限声明<br><br>'
                    '导出 HTML，可直接打印成 PDF 交给老师。</div>', unsafe_allow_html=True)
        st.write("")
        try:
            import pdf_report
            if pdf_report.available():
                _pdf = pdf_report.build_pdf(
                    title, {"data_note": DATA_NOTE},
                    [("当前匹配度", f"{score * 100:.1f}%"),
                     ("明显缺口", f"{int((gaps['缺口'] > .5).sum())} 项"),
                     ("建议补修", f"{len(path)} 门"),
                     ("补修后", f"{final * 100:.1f}%")],
                    gaps.to_dict("records"),
                    path,
                    [{"课程": n, "学期": COURSE_BY_NAME[n]["term_label"],
                      "学分": COURSE_BY_NAME[n]["credits"]} for n in sel],
                    VERSION)
                st.download_button("⬇  下载诊断报告（PDF）", data=_pdf,
                                   file_name=f"数途诊断报告_{date.today().isoformat()}.pdf",
                                   mime="application/pdf", **W)
        except Exception as _e:  # noqa: BLE001
            st.caption(f"PDF 生成不可用：{_e}")

        st.download_button("⬇  下载诊断报告（HTML）",
                           build_report(sel, cov, demand, score, gaps, path, final, title).encode(),
                           file_name=f"数途诊断报告_{date.today().isoformat()}.html",
                           mime="text/html", **W)


def build_report(sel, cov, demand, score, gaps, path, final, title) -> str:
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
        f"<td>{COURSE_BY_NAME[n]['category']}</td></tr>" for n in sel)
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>数途诊断报告</title><style>
 body{{font-family:"PingFang SC","Microsoft YaHei",sans-serif;color:#142B48;max-width:880px;
   margin:36px auto;padding:0 22px;line-height:1.75}}
 h2{{font-size:15px;margin:26px 0 10px;border-left:4px solid #3978D5;padding-left:9px}}
 table{{width:100%;border-collapse:collapse;font-size:12px;margin:8px 0}}
 th{{background:#142B48;color:#fff;font-weight:600;padding:7px 9px;text-align:left}}
 td{{border-bottom:1px solid #E6EAF2;padding:6px 9px}} td.c,th.c{{text-align:center}}
 .hd{{background:#142B48;color:#fff;border-radius:10px;padding:20px 24px}}
 .hd h1{{margin:0 0 6px;font-size:22px}} .hd div{{font-size:12px;opacity:.82;line-height:1.8}}
 .box{{display:flex;gap:10px;margin:14px 0}} .b{{flex:1;border:1px solid #E6EAF2;
   border-radius:8px;padding:11px 13px}} .b b{{display:block;font-size:21px;color:#3978D5}}
 .b span{{font-size:11px;color:#64748B}}
 .note{{background:#F5F7FA;border:1px solid #E6EAF2;border-radius:8px;padding:12px 16px;
   font-size:11.5px;color:#475569;line-height:1.8}}
</style></head><body>
<div class="hd"><h1>数途 · 课程—岗位匹配诊断报告</h1>
<div>报告范围：{title}　｜　生成日期：{date.today().isoformat()}　｜　指标版本：{VERSION}<br>
数据说明：{DATA_NOTE}</div></div>
<div class="box"><div class="b"><b>{score * 100:.1f}%</b><span>当前匹配度</span></div>
<div class="b"><b>{int((gaps['缺口'] > .5).sum())} 项</b><span>明显缺口</span></div>
<div class="b"><b>{len(path)} 门</b><span>建议补修</span></div>
<div class="b"><b>{final * 100:.1f}%</b><span>补修后预计</span></div></div>
<h2>一、已修课程（{len(sel)} 门，{sum(COURSE_BY_NAME[n]['credits'] for n in sel):g} 学分）</h2>
<table><tr><th>课程</th><th class="c">学期</th><th class="c">学分</th><th>类别</th></tr>{course_rows}</table>
<h2>二、能力覆盖与缺口</h2>
<table><tr><th>能力维度</th><th class="c">需求</th><th class="c">覆盖</th><th class="c">缺口</th>
<th>覆盖来源</th></tr>{gap_rows}</table>
<h2>三、补修路径</h2>
<table><tr><th class="c">学期</th><th>课程</th><th class="c">学分</th><th class="c">提升</th>
<th class="c">累计</th><th>补齐的能力</th></tr>{path_rows}</table>
<h2>四、方法与局限</h2>
<div class="note">c<sub>i</sub> = Σ(学分×编码) ÷ Σ(学分×3)；M<sub>j</sub> = Σ w<sub>ij</sub>·c<sub>i</sub>。
编码 0—3：未发现覆盖 / 间接涉及 / 有明确教学内容 / 明确教学且含实践训练。<br>
本报告衡量的是<b>课程体系对岗位技能的覆盖程度</b>，不是毕业生就业率，也不是学生个人能力；
不应以单一分数作为课程增删的唯一依据。</div>
</body></html>"""


# ---------------------------------------------------------------- 6 数据管理
def page_data():
    topbar("数据管理中心")
    sec("数据来源与版本", "可追溯是这套系统的底线")

    c1, c2, c3 = st.columns(3, gap="small")
    with c1:
        kpi("课程数据", f"{len(COURSES)}", "门", "公开培养方案整理版", "📚")
    with c2:
        kpi("岗位数据", f"{len(JOBS)}", "个", "示例库，待接入全量 3855", "💼")
    with c3:
        kpi("指标版本", VERSION.split("-")[0], "", VERSION, "🏷️")

    st.write("")
    left, right = st.columns([1.2, 1], gap="small")
    with left:
        sec("更新记录", "最近 5 条")
        st.dataframe(pd.DataFrame([
            {"时间": "2026-12-01", "内容": "按六模块架构重构，新增驾驶舱与匹配矩阵", "操作": "系统"},
            {"时间": "2026-12-01", "内容": "能力维度统一为 7 项，课程增加核心知识点", "操作": "系统"},
            {"时间": "2026-11-30", "内容": "岗位库扩充至 12 个，按 5 类方向归类", "操作": "系统"},
            {"时间": "2026-11-30", "内容": "计分口径改为学分加权覆盖度 M = Σw·c", "操作": "系统"},
            {"时间": "2026-11-15", "内容": "首版原型上线", "操作": "系统"},
        ]), hide_index=True, height=230, **W)
    with right:
        sec("导出与合规")
        st.markdown('<div class="note">导出当前课程库与岗位库，可用于备份或交给评审复核。</div>',
                    unsafe_allow_html=True)
        st.write("")
        st.download_button("⬇ 课程库 CSV",
                           pd.DataFrame([{"课程名称": c["name"], "类别": c["category"],
                                          "学分": c["credits"], "知识点": c["knowledge"],
                                          **{DIM_NAME[k]: c[k] for k in DIM_KEYS}}
                                         for c in COURSES]).to_csv(index=False).encode("utf-8-sig"),
                           file_name="课程库.csv", mime="text/csv", **W)
        st.download_button("⬇ 岗位库 CSV",
                           pd.DataFrame([{"岗位": j["name"], "方向": CAT_NAME[j["cat"]],
                                          **{DIM_NAME[k]: j["demand"][k] for k in DIM_KEYS}}
                                         for j in JOBS]).to_csv(index=False).encode("utf-8-sig"),
                           file_name="岗位库.csv", mime="text/csv", **W)
        st.markdown('<div class="warnbox" style="margin-top:10px">数据合规：岗位只取公开招聘公告，'
                    '记录来源与采集日期；院系上传数据须书面授权，分析后删除。</div>',
                    unsafe_allow_html=True)



# ---------------------------------------------------------------- 7 院校对比
def school_coverage(courses: list[dict]) -> dict[str, float]:
    out = {}
    for k in DIM_KEYS:
        pool = [c for c in courses if c[k] > 0]
        denom = sum(c["credits"] for c in pool) * 3
        out[k] = (sum(c["credits"] * c[k] for c in courses) / denom) if denom else 0.0
    return out


def page_compare():
    topbar("院校对比")
    sec("多校培养方案对比", "同一把尺子量不同学校")
    schools = db.list_schools()
    if len(schools) < 2:
        st.markdown('<div class="warnbox">至少需要两所学校才能对比。请先在顶部新建一所。</div>',
                    unsafe_allow_html=True)
        return

    name_of = {x["id"]: f'{x["name"]}·{x["major"]}' for x in schools}
    ids = [x["id"] for x in schools]
    picked = st.multiselect("选择学校（2—4 所）", ids, default=ids[:3],
                            format_func=lambda i: name_of[i])
    if len(picked) < 2:
        st.markdown('<div class="warnbox">请至少选择两所学校。</div>', unsafe_allow_html=True)
        return

    covs = {sid: school_coverage(db.courses_of(sid)) for sid in picked}

    # 表一：方向匹配度
    rows, best = [], {}
    for cid, cname, _c, _d in CATEGORIES:
        d = cat_demand(cid)
        vals = {sid: match_score(covs[sid], d) for sid in picked}
        r = {"岗位方向": cname}
        for sid in picked:
            r[name_of[sid]] = round(vals[sid] * 100, 1)
        r["差异"] = round((max(vals.values()) - min(vals.values())) * 100, 1)
        best[cname] = max(vals, key=vals.get)
        rows.append(r)

    def cell(v, lo=40, hi=85):
        t = max(0.0, min(1.0, (v - lo) / (hi - lo)))
        return f'rgba(57,120,213,{0.10 + 0.75 * t:.2f})', ("#fff" if t > 0.62 else "#142B48")

    head = "".join(f'<th class="c">{name_of[s]}</th>' for s in picked)
    body = []
    for r in rows:
        cells = []
        for s in picked:
            bg, fg = cell(r[name_of[s]])
            cells.append(f'<td class="c" style="background:{bg};color:{fg};font-weight:600">'
                         f'{r[name_of[s]]:.1f}</td>')
        body.append(f'<tr><td><b>{r["岗位方向"]}</b></td>{"".join(cells)}'
                    f'<td class="c" style="color:#B26A00">{r["差异"]:.1f}</td></tr>')
    st.markdown(f'<table class="dt"><thead><tr><th>岗位方向</th>{head}'
                f'<th class="c">差异</th></tr></thead><tbody>{"".join(body)}</tbody></table>',
                unsafe_allow_html=True)
    st.caption("数值 = 该校课程体系对该方向技能需求的加权匹配度（0—100）。"
               "「差异」= 最高分与最低分之差，越大说明校际培养方案分歧越大。")

    st.write("")
    left, right = st.columns([1, 1], gap="small")
    with left:
        sec("能力覆盖对比", "七项能力")
        rows2 = []
        for k in DIM_KEYS:
            r = {"能力维度": DIM_NAME[k]}
            for sid in picked:
                r[name_of[sid]] = round(covs[sid][k] * 3, 2)
            rows2.append(r)
        st.dataframe(pd.DataFrame(rows2), hide_index=True, **W)
    with right:
        sec("结论", "自动生成")
        top_dir = max(rows, key=lambda r: r["差异"])
        lines = []
        for cname, sid in best.items():
            lines.append(f"· <b>{cname}</b> 最匹配 {name_of[sid]}")
        st.markdown(
            f'<div class="concl">✔ <b>{top_dir["岗位方向"]}</b> 的校际差异最大（{top_dir["差异"]:.1f} 分），'
            f'说明这个方向最依赖培养方案的侧重点。<br>'
            + "<br>".join(lines[:3]) +
            f'<br>✔ 差异越小（如同为 {min(rows, key=lambda r: r["差异"])["岗位方向"]} 方向），'
            f'说明各校课程供给比较接近。</div>', unsafe_allow_html=True)

    st.write("")
    exp = pd.DataFrame(rows)
    st.download_button("⬇ 导出对比表 CSV", exp.to_csv(index=False).encode("utf-8-sig"),
                       file_name="院校对比.csv", mime="text/csv", **W)


# ---------------------------------------------------------------- 侧栏
PAGES = [
    ("数据驾驶舱", page_dashboard),
    ("课程体系管理", page_courses),
    ("就业岗位数据库", page_jobs),
    ("智能匹配诊断", page_match),
    ("诊断报告中心", page_report),
    ("院校对比", page_compare),
    ("数据管理中心", page_data),
]

with st.sidebar:
    st.markdown('<div class="brand"><div class="logo">🎓</div><div>'
                '<div class="t1">数途</div><div class="t2">高校数学专业数据诊断平台</div>'
                '</div></div>', unsafe_allow_html=True)
    choice = st.radio("导航", [p[0] for p in PAGES], label_visibility="collapsed")
    st.write("")
    st.markdown(f'<div class="note" style="color:#8FA6C4;border-top:1px solid rgba(255,255,255,.1);'
                f'padding-top:12px;font-size:11px">指标版本 {VERSION}<br>{DATA_NOTE}<br><br>'
                f'输出仅为课程规划参考，不构成就业预测。</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- 学校选择条（页面顶部）
def _sync_courses(sid: str) -> None:
    new = db.courses_of(sid)
    COURSES[:] = new
    COURSE_BY_NAME.clear()
    COURSE_BY_NAME.update({c["name"]: c for c in new})
    COURSE_ORDER[:] = [c["name"] for c in new]


_ALL = db.list_schools()
SCHOOL_BY_ID.clear()
SCHOOL_BY_ID.update({s["id"]: s for s in _ALL})
st.session_state.setdefault("school_id", _ALL[0]["id"] if _ALL else "")

_ids = [s["id"] for s in _ALL] + ["__new__"]
_c1, _c2 = st.columns([1.05, 3.2], gap="small")
with _c1:
    _picked = st.selectbox(
        "选择学校", _ids,
        index=_ids.index(st.session_state["school_id"]) if st.session_state["school_id"] in _ids else 0,
        format_func=lambda i: "＋ 新建学校" if i == "__new__"
        else f'{SCHOOL_BY_ID[i]["name"]} · {SCHOOL_BY_ID[i]["major"]}',
        label_visibility="collapsed")

_cur = SCHOOL_BY_ID.get(st.session_state["school_id"])
with _c2:
    if _cur:
        st.markdown(f'<div class="note" style="padding-top:9px">培养方案更新 {_cur["updated"]} ｜ '
                    f'{_cur["n_courses"]} 门课程 ｜ 来源：{_cur["source"] or "—"}'
                    f'{" ｜ " + _cur["note"] if _cur["note"] else ""}</div>', unsafe_allow_html=True)

if _picked == "__new__":
    with st.form("new_school", clear_on_submit=True):
        a, b, c = st.columns([1, 1, 1.4])
        with a:
            n_name = st.text_input("学校名称", placeholder="如 南京大学")
        with b:
            n_major = st.text_input("专业名称", placeholder="如 数学与应用数学")
        with c:
            n_copy = st.selectbox("课程模板", ["（空课程库）"] + [s["name"] for s in _ALL])
        n_note = st.text_input("一句话特点（可选）", placeholder="如 偏基础数学，选修自由度大")
        if st.form_submit_button("创建并切换到该校", **W):
            if not n_name.strip():
                st.error("学校名称不能为空")
            else:
                src = next((s["id"] for s in _ALL if s["name"] == n_copy), None)
                new_id = db.create_school(n_name.strip(), n_major.strip() or "数学类",
                                          n_note.strip(), "用户新建", src)
                st.session_state["school_id"] = new_id
                st.session_state.pop("courses", None)
                st.rerun()
    st.stop()

if _picked != st.session_state["school_id"]:
    st.session_state["school_id"] = _picked
    st.session_state.pop("courses", None)
    st.rerun()

_sync_courses(st.session_state["school_id"])
st.write("")

for name, fn in PAGES:
    if choice == name:
        fn()
        break
