@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 啟動線上請假系統...
set "LEAVE_DEMO=1"
set "LEAVE_DEBUG=0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" app.py
) else (
  python app.py
)
pause
