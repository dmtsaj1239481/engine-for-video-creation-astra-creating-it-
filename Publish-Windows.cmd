@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python scripts/publish.py
) else (
  py -3 scripts/publish.py
)
pause
