@echo off
setlocal
echo Starting optional local hook in this window. Press Ctrl+C here to stop.
where py.exe >nul 2>&1
if errorlevel 1 goto python
py -3 "%~dp0hook_server.py"
exit /b %errorlevel%

:python
python.exe "%~dp0hook_server.py"
exit /b %errorlevel%
