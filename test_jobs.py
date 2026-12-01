# -*- coding: utf-8 -*-
"""逐个岗位跑一遍智能匹配诊断页，复现/验证 StreamlitDuplicateElementId。"""
from streamlit.testing.v1 import AppTest

at = AppTest.from_file("app.py", default_timeout=180)
at.run()
at.sidebar.radio[0].set_value("智能匹配诊断").run()
print("进入诊断页:", "OK" if not at.exception else str(at.exception[0].value)[:200])

opts = list(at.selectbox[0].options) if at.selectbox else []
print("岗位数:", len(opts))

bad = 0
for i, name in enumerate(opts):
    t = AppTest.from_file("app.py", default_timeout=180)
    t.run()
    t.sidebar.radio[0].set_value("智能匹配诊断").run()
    t.selectbox[0].set_value(name).run()
    if t.exception:
        bad += 1
        print(f"  [{i}] {name} FAIL: {str(t.exception[0].value)[:150]}")
print("失败数:", bad, "/", len(opts))

# 报告中心也跑一遍
t = AppTest.from_file("app.py", default_timeout=180)
t.run()
t.sidebar.radio[0].set_value("诊断报告中心").run()
t.selectbox[0].set_value(list(t.selectbox[0].options)[-1]).run()
print("报告中心切换岗位:", "OK" if not t.exception else str(t.exception[0].value)[:200])
