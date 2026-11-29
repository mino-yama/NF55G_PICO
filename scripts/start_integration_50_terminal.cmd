@echo off
setlocal
cd /d "%~dp0.."
title NF55G V3 - Target 50 sets
echo NF55G integration continuity test V3
echo Previous completed sets: 1. Running remaining 49 sets. Total target: 50.
echo Command interval: 0.1 seconds. Between sets: 60 seconds.
echo Keep this terminal open. COM6 is released after setup for your monitor.
echo.
".venv\Scripts\python.exe" -u -B "scripts\run_integration_terminal_50.py"
set "test_exit_code=%errorlevel%"
echo.
echo Test process exited with code %test_exit_code%. See the recorded result.json.
pause
exit /b %test_exit_code%
