# -*- coding: utf-8 -*-
"""把六个页面各跑一遍，确认没有运行时异常（AppTest 只跑默认页是不够的）。"""
import sys

from streamlit.testing.v1 import AppTest

PAGES = ["数据驾驶舱", "课程体系管理", "就业岗位数据库",
         "智能匹配诊断", "诊断报告中心", "院校对比", "数据管理中心"]
fail = 0

for page in PAGES:
    at = AppTest.from_file("app.py", default_timeout=180)
    at.session_state["authed"] = True
    at.run()
    if at.exception:
        print(f"[{page}] INIT FAIL: {str(at.exception[0].value)[:300]}")
        fail += 1
        continue
    at.sidebar.radio[0].set_value(page).run()
    if at.exception:
        print(f"[{page}] FAIL: {str(at.exception[0].value)[:400]}")
        fail += 1
    else:
        print(f"[{page}] OK  markdown={len(at.markdown)} plotly={len(at.get('plotly_chart'))}")

sys.exit(1 if fail else 0)
