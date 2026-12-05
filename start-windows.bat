@echo off
rem Double-click this file to open the joseki library in your browser (Windows).
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && (py -3 pipeline\serve.py & goto :end)
where python >nul 2>nul && (python pipeline\serve.py & goto :end)
echo 没有找到 Python，直接用浏览器打开 index.html（功能相同，只是不会自动刷新到最新数据）。
echo Python was not found, so index.html is opened directly in the browser (same features).
start "" "%~dp0index.html"
pause
:end
