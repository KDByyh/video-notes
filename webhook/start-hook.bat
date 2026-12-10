@echo off
rem 前台启动 hook 服务（数据目录固定为 %USERPROFILE%\.dsh\video-notes-hook）
cd /d "%~dp0"
echo Starting hook server on 127.0.0.1:8765 ...
start "" /min "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" "%~dp0hook_server.py"
timeout /t 2 >nul
curl -s http://127.0.0.1:8765/health
echo.
echo Server running in background (no window).
echo Queue: %USERPROFILE%\.dsh\video-notes-hook\queue.jsonl
echo Stop:  taskkill /F /IM pythonw.exe
pause
