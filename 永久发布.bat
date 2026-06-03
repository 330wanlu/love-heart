@echo off
chcp 65001 >nul
title 爱心动画 - 永久发布
set PYTHON=e:\AI\python\python.exe
set SCRIPT=%~dp0generate_love.py

echo.
echo  ========================================
echo   发布永久链接（关掉电脑也能打开）
echo  ========================================
echo.
echo  首次使用需登录 GitHub，按提示操作即可。
echo.

"%PYTHON%" -u "%SCRIPT%" -t "永远爱你" -s "想你了，我的小宝贝" --deploy

echo.
pause
