@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  echo Run setup.ps1 first. See README.md.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m streamlit run ui/workbench_app.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
pause
