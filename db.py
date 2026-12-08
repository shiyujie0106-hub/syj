# -*- coding: utf-8 -*-
"""
数途 · 数据持久化层（SQLite）
================================
三张表：schools / courses / jobs。首次运行自动建表，并从 data.py 的示例数据灌入。

注意（部署前必读）：
  · 本地运行：数据写在同目录 shutu.db，重启后仍在。
  · Streamlit Cloud：容器文件系统是临时的，重启/重新部署会清空 shutu.db。
    真要在云端持久化，请把 DB_PATH 换成托管 Postgres（Neon / Supabase）或挂载卷。
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

from data import DIM_KEYS, JOBS, SCHOOLS, TERM_LABELS, school_courses

DB_PATH = Path(__file__).parent / "shutu.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS schools (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, major TEXT, note TEXT,
    source TEXT, updated TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS courses (
    school_id TEXT NOT NULL, name TEXT NOT NULL, category TEXT, credits REAL,
    term INTEGER, knowledge TEXT, basis TEXT, practice INTEGER DEFAULT 0,
    M1 INTEGER DEFAULT 0, M2 INTEGER DEFAULT 0, M3 INTEGER DEFAULT 0,
    M4 INTEGER DEFAULT 0, M5 INTEGER DEFAULT 0, M6 INTEGER DEFAULT 0,
    M7 INTEGER DEFAULT 0,
    PRIMARY KEY (school_id, name)
);
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY, name TEXT, cat TEXT, city TEXT, degree TEXT,
    salary_low INTEGER, salary_high INTEGER, note TEXT,
    M1 INTEGER, M2 INTEGER, M3 INTEGER, M4 INTEGER, M5 INTEGER, M6 INTEGER, M7 INTEGER
);
"""


@contextmanager
def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """建表；若为空则用 data.py 的示例数据灌入。"""
    with _conn() as c:
        c.executescript(_SCHEMA)
        if c.execute("SELECT COUNT(*) FROM schools").fetchone()[0] == 0:
            for s in SCHOOLS:
                c.execute("INSERT OR REPLACE INTO schools(id,name,major,note,source,updated)"
                          " VALUES(?,?,?,?,?,?)",
                          (s["id"], s["name"], s["major"], s["note"], s["source"], s["updated"]))
                _insert_courses(c, s["id"], school_courses(s["id"]))
        if c.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 0:
            for j in JOBS:
                c.execute("INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (j["id"], j["name"], j["cat"], j["city"], j["degree"],
                           j["salary"][0], j["salary"][1], j["note"],
                           *[j["demand"][k] for k in DIM_KEYS]))


def _insert_courses(c, school_id: str, rows) -> None:
    for r in rows:
        c.execute(
            "INSERT OR REPLACE INTO courses"
            "(school_id,name,category,credits,term,knowledge,basis,practice,"
            "M1,M2,M3,M4,M5,M6,M7) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (school_id, r["name"], r.get("category", ""), float(r.get("credits", 0)),
             int(r.get("term", 1)), r.get("knowledge", ""), r.get("basis", ""),
             int(bool(r.get("practice", 0))), *[int(r.get(k, 0)) for k in DIM_KEYS]))


# ---------------------------------------------------------------- 学校
def list_schools() -> list[dict]:
    with _conn() as c:
        rows = c.execute("SELECT * FROM schools ORDER BY created_at").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["n_courses"] = c.execute("SELECT COUNT(*) FROM courses WHERE school_id=?",
                                       (d["id"],)).fetchone()[0]
            out.append(d)
        return out


def get_school(sid: str) -> dict | None:
    with _conn() as c:
        r = c.execute("SELECT * FROM schools WHERE id=?", (sid,)).fetchone()
        return dict(r) if r else None


def create_school(name: str, major: str, note: str = "", source: str = "",
                  copy_from: str | None = None) -> str:
    """新建学校；copy_from 指定复制哪所学校的课程体系（None = 空课程库）。"""
    sid = "s" + str(abs(hash(name)))[:8]
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO schools(id,name,major,note,source,updated)"
                  " VALUES(?,?,?,?,?,date('now'))", (sid, name, major, note, source))
        if copy_from:
            rows = c.execute("SELECT * FROM courses WHERE school_id=?", (copy_from,)).fetchall()
            for r in rows:
                _insert_courses(c, sid, [dict(r)])
    return sid


def delete_school(sid: str) -> None:
    with _conn() as c:
        c.execute("DELETE FROM courses WHERE school_id=?", (sid,))
        c.execute("DELETE FROM schools WHERE id=?", (sid,))


# ---------------------------------------------------------------- 课程
def courses_of(sid: str) -> list[dict]:
    with _conn() as c:
        rows = c.execute("SELECT * FROM courses WHERE school_id=? ORDER BY term, name",
                         (sid,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["term_label"] = TERM_LABELS.get(d["term"], "")
        d["practice"] = bool(d["practice"])
        out.append(d)
    return out


def replace_courses(sid: str, df: pd.DataFrame) -> int:
    """用上传/编辑后的表整体替换某校课程；返回写入行数。"""
    rows = []
    for _, r in df.iterrows():
        name = str(r.get("课程名称", "")).strip()
        if not name or name == "nan":
            continue
        rows.append({
            "name": name,
            "category": str(r.get("课程类别", "")).strip(),
            "credits": float(r.get("学分", 0) or 0),
            "term": int(r.get("学期序", 1) or 1),
            "knowledge": str(r.get("核心知识点", "")).strip(),
            "basis": str(r.get("判定依据", "")).strip(),
            **{k: int(r.get(k, 0) or 0) for k in DIM_KEYS},
        })
    with _conn() as c:
        c.execute("DELETE FROM courses WHERE school_id=?", (sid,))
        _insert_courses(c, sid, rows)
    return len(rows)


def update_school_meta(sid: str, **kw) -> None:
    keys = [k for k in ("name", "major", "note", "source") if k in kw]
    if not keys:
        return
    with _conn() as c:
        c.execute(f"UPDATE schools SET {', '.join(k + '=?' for k in keys)} WHERE id=?",
                  (*[kw[k] for k in keys], sid))


# ---------------------------------------------------------------- 岗位
def list_jobs() -> list[dict]:
    with _conn() as c:
        rows = c.execute("SELECT * FROM jobs").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["salary"] = (d.pop("salary_low"), d.pop("salary_high"))
        d["demand"] = {k: d.pop(k) for k in DIM_KEYS}
        out.append(d)
    return out


def update_job_demands(rows: dict) -> int:
    """rows: {岗位名: {M1: 0-3, ...}}"""
    n = 0
    with _conn() as c:
        for name, d in rows.items():
            c.execute(
                "UPDATE jobs SET M1=?,M2=?,M3=?,M4=?,M5=?,M6=?,M7=? WHERE name=?",
                (*[int(d.get(k, 0)) for k in DIM_KEYS], name))
            n += 1
    return n
