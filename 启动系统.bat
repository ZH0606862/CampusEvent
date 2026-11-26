@echo off
chcp 65001 >nul
title CampusEvent 校园活动报名与管理系统 v2.0
echo ========================================================
echo     CampusEvent 校园活动报名系统 v2.0 正在启动...
echo ========================================================
cd /d "%~dp0"

echo [1/2] 正在后台启动 Web 服务...
echo 访问地址: http://127.0.0.1:5001
echo.

:: 延时 2 秒唤起浏览器，确保后台 Python 服务已完全监听端口，避免浏览器提示“无法访问”
start "" powershell -NoProfile -Command "Start-Sleep -Seconds 2; Start-Process 'http://127.0.0.1:5001'"

echo [2/2] 正在运行服务中（请保持本黑窗口开启，勿关闭）...
echo 若浏览器未自动加载，请手动在浏览器地址栏输入: http://127.0.0.1:5001
echo 按 Ctrl + C 可停止服务。
echo ========================================================
echo.

".venv\Scripts\python.exe" app.py
pause
