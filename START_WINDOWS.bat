@echo off
cd /d "%~dp0"
echo TTRL Pair Ladder - Synthetic Paper Research Terminal
echo Open http://127.0.0.1:8787 after the server starts.
py -3 -m backend.server --port 8787
pause
