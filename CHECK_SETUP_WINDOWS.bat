@echo off
cd /d "%~dp0"
echo TTRL offline setup diagnostics - no activation or configuration changes.
py -3 scripts\setup_check.py
set "TTRL_CHECK_RESULT=%ERRORLEVEL%"
echo.
pause
exit /b %TTRL_CHECK_RESULT%
