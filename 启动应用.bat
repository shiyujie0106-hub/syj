@echo off
cd /d "%~dp0"
title shutu app

if exist ".venv\Scripts\streamlit.exe" goto run

echo [1/2] Creating python environment (first run only)...
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if not exist ".venv\Scripts\python.exe" (
  echo Python not found. Install Python 3.10+ first, or run: pip install -r requirements.txt
  pause
  exit /b 1
)
echo [2/2] Installing dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements.txt

:run
echo.
echo Starting... the browser will open automatically.
echo Keep this window open. Press Ctrl+C to stop.
echo.
".venv\Scripts\streamlit.exe" run app.py
pause
