@echo off
setlocal

REM Serves the static frontend on http://127.0.0.1:5173/frontend/index.html
REM Usage: scripts\start-frontend.bat

cd /d %~dp0\..

python -m http.server 5173
