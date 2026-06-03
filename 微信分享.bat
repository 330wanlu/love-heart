@echo off
chcp 65001 >nul
title 爱心动画 - 微信分享
set PYTHON=e:\AI\python\python.exe
set SCRIPT=%~dp0generate_love.py

echo.
echo  ========================================
echo   正在生成爱心动画并创建微信分享链接...
echo  ========================================
echo.
echo  链接生成后，复制粘贴到微信发送即可。
echo  请保持本窗口打开，关闭后链接会失效。
echo.

"%PYTHON%" -u "%SCRIPT%" -t "永远爱你" -s "想你了，我的小宝贝" --share
