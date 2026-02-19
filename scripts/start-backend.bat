@echo off
setlocal enabledelayedexpansion

REM Starts the FastAPI backend on http://127.0.0.1:8000
REM Usage: scripts\start-backend.bat

cd /d %~dp0\..

if not exist .venv\\Scripts\\activate.bat (
  echo [start-backend] .venv not found. Create it first: python -m venv .venv
  exit /b 1
)

call .venv\\Scripts\\activate.bat

python -m uvicorn backend.app:app --reload --port 8000
