# -*- coding: utf-8 -*-
"""
把两份 Excel 汇总成 job_stats.json（供 data.py 读取）。

输入：
  薪资区间表.xlsx        —— 岗位方向年薪区间、行业门类均薪、城市岗位分布
  三城数学类岗位对比.xlsx —— 3855 条岗位明细（城市/方向/学历/单位/日期/来源链接）

输出：
  job_stats.json
    by_dir: {方向: {n_posts, n_hires, cities:{}, degrees:{}, units:[...], urls:[...], date_from, date_to}}
    salary: {方向: {北京:[low,high], 上海:[...], 郑州:[...]}}
    city:   {城市: {n_posts, n_hires}}
    total:  {n_posts, n_hires}
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

XLSX_SALARY = Path(r"D:\software\xwechat_files\wxid_eeg09effxfcc22_2182\msg\file\2026-12\薪资区间表.xlsx")
XLSX_JOBS = Path(r"D:\software\xwechat_files\wxid_eeg09effxfcc22_2182\msg\file\2026-12\三城数学类岗位对比.xlsx")
OUT = Path(r"D:\dsh\shutu-app\job_stats.json")

# 六个方向（与计划书 4.8 一致）
DIRS = ["教学/教师", "统计/审计", "数据/算法/AI", "管理/行政", "科研", "其他"]


def norm_dir(v: str) -> str:
    v = str(v).strip()
    for d in DIRS:
        if v.startswith(d[:2]) or d in v:
            return d
    return "其他"


def parse_range(s):
    """'17.1 ~ 28.5' -> (17.1, 28.5)"""
    nums = re.findall(r"\d+\.?\d*", str(s))
    if len(nums) >= 2:
        return [float(nums[0]), float(nums[1])]
    return None


def main() -> None:
    jobs = pd.read_excel(XLSX_JOBS, sheet_name=0)
    jobs.columns = [str(c).strip() for c in jobs.columns]
    print("岗位明细：", jobs.shape, list(jobs.columns))

    jobs["方向"] = jobs["方向"].map(norm_dir)
    jobs["招聘人数"] = pd.to_numeric(jobs["招聘人数"], errors="coerce").fillna(1).astype(int)

    by_dir = {}
    for d, g in jobs.groupby("方向"):
        dates = pd.to_datetime(g["发布日期"], errors="coerce")
        by_dir[d] = {
            "n_posts": int(len(g)),
            "n_hires": int(g["招聘人数"].sum()),
            "cities": dict(Counter(g["城市"]).most_common()),
            "degrees": dict(Counter(g["学历要求"].fillna("未注明")).most_common()),
            "units": [u for u, _ in Counter(g["招聘单位"].dropna()).most_common(6)],
            "urls": [u for u, _ in Counter(g["notice_url"].dropna()).most_common(3)],
            "date_from": str(dates.min().date()) if dates.notna().any() else "",
            "date_to": str(dates.max().date()) if dates.notna().any() else "",
        }

    # 薪资区间表：岗位方向 -> 城市 -> [low, high]（单位：万元/年）
    sal = pd.read_excel(XLSX_SALARY, sheet_name=1)
    sal.columns = [str(c).strip() for c in sal.columns]
    print("薪资表：", list(sal.columns))
    salary = {}
    for _, r in sal.iterrows():
        name = str(r["岗位方向"]).strip()
        rec = {}
        for col, city in (("北京 年薪区间（万）", "北京"),
                          ("上海 年薪区间（万）", "上海"),
                          ("河南（郑州参考） 年薪区间（万）", "郑州")):
            if col in sal.columns:
                v = parse_range(r[col])
                if v:
                    rec[city] = v
        if rec:
            salary[name] = rec

    # 城市汇总
    city = {}
    try:
        c = pd.read_excel(XLSX_JOBS, sheet_name=3)
        c.columns = [str(x).strip() for x in c.columns]
        for _, r in c.iterrows():
            if str(r["城市"]).strip() in ("合计", "nan"):
                continue
            city[str(r["城市"]).strip()] = {"n_posts": int(r["岗位数"]), "n_hires": int(r["招聘人数"])}
    except Exception as e:  # noqa: BLE001
        print("城市汇总读取失败：", e)

    data = {
        "by_dir": by_dir,
        "salary": salary,
        "city": city,
        "total": {"n_posts": int(len(jobs)), "n_hires": int(jobs["招聘人数"].sum())},
        "source": "三城数学类岗位对比.xlsx · 岗位明细；薪资区间表.xlsx · 岗位方向与年薪",
        "date_from": str(pd.to_datetime(jobs["发布日期"], errors="coerce").min().date()),
        "date_to": str(pd.to_datetime(jobs["发布日期"], errors="coerce").max().date()),
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n写入 {OUT.name}")
    print("总量：", data["total"], data["date_from"], "→", data["date_to"])
    for d in DIRS:
        s = by_dir.get(d)
        if s:
            print(f"  {d:10s} 岗位 {s['n_posts']:5d}  招聘 {s['n_hires']:5d}  "
                  f"城市 {list(s['cities'])}  学历 {list(s['degrees'])[:3]}")
    print("薪资方向数：", len(salary))


if __name__ == "__main__":
    main()
