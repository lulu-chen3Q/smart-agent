@echo off
rem ============================================================
rem  Start backend: infra check -> uv sync -> migrations -> uvicorn
rem  URL: http://localhost:8000  (docs: /docs, UI: /app, admin: /admin)
rem ============================================================
chcp 65001 >nul
setlocal
pushd "%~dp0.."
title Ecom Backend - FastAPI :8000

rem uv may have been installed after the current PATH was loaded.
where uv >nul 2>nul
if errorlevel 1 set "PATH=%LOCALAPPDATA%\Microsoft\WinGet\Links;%USERPROFILE%\.local\bin;%PATH%"
where uv >nul 2>nul
if errorlevel 1 (
    echo [ERROR] uv not found. Install it first: winget install astral-sh.uv
    pause
    exit /b 1
)

call "%~dp0start-infra.bat"

set "PYTHONPATH=%CD%"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

if not exist ".venv\Scripts\python.exe" (
    echo [backend] Creating virtualenv and installing dependencies ...
    uv sync
) else (
    echo [backend] Syncing Python dependencies ...
    uv sync
)

echo [backend] Applying database migrations ...
uv run alembic upgrade head
if errorlevel 1 (
    echo [ERROR] Alembic migration failed. Is PostgreSQL reachable on 5432?
    pause
    exit /b 1
)

echo.
echo [backend] Starting FastAPI at http://localhost:8000 ...
echo [backend]   API docs : http://localhost:8000/docs
echo [backend]   Customer : http://localhost:8000/app
echo [backend]   Admin    : http://localhost:8000/admin
echo.
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
popd
endlocal
