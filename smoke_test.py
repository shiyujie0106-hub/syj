# -*- coding: utf-8 -*-
"""把三个页面都跑一遍，确认没有运行时异常（AppTest 只跑默认页是不够的）。"""
import sys

from streamlit.testing.v1 import AppTest

PAGES = ["学生诊断", "院系诊断", "方法与数据"]
fail = 0

for page in PAGES:
    at = AppTest.from_file("app.py", default_timeout=180)
    at.run()
    if at.exception:
        print(f"[{page}] 初次运行异常：{at.exception[0].value}")
        fail += 1
        continue
    at.sidebar.radio[0].set_value(page).run()
    if at.exception:
        print(f"[{page}] FAIL：{at.exception[0].value}")
        for e in at.exception:
            print("   ", e.value)
        fail += 1
    else:
        print(f"[{page}] OK  markdown={len(at.markdown)} dataframe={len(at.dataframe)} "
              f"plotly={len(at.get('plotly_chart'))}")

# 学生端交互：点“大一”预填后应当无异常且课程数变化
at = AppTest.from_file("app.py", default_timeout=180)
at.run()
at.button[0].click().run()
print("预填按钮后：", "OK" if not at.exception else at.exception[0].value)

sys.exit(1 if fail else 0)
