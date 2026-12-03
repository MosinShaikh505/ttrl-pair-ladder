@echo off
cd /d "%~dp0"
echo TTRL Pair Ladder - Synthetic Paper Research Terminal
py -3 scripts\setup_check.py
if errorlevel 1 (
  echo Setup check blocked startup. Review the findings above.
  pause
  exit /b 2
)
echo Open http://127.0.0.1:8787 after the server starts.
py -3 -m backend.server --port 8787
pause
