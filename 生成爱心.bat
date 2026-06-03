@echo off
chcp 65001 >nul
set PYTHON=e:\AI\python\python.exe
set SCRIPT=%~dp0generate_love.py

"%PYTHON%" "%SCRIPT%" -t "永远爱你" -s "想你了，我的小宝贝" --open
echo.
echo 微信请用「微信分享.bat」生成链接，不要发 HTML 文件。
pause
