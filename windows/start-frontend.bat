@echo off
rem ============================================================
rem  Start frontend dev server (Vite) on http://localhost:5173
rem  /api requests are proxied to the backend on :8000
rem ============================================================
chcp 65001 >nul
setlocal
pushd "%~dp0..\frontend"
title Ecom Frontend - Vite :5173

where npm >nul 2>nul
if errorlevel 1 (
    echo [ERROR] npm not found. Install Node.js 20+ first.
    pause
    exit /b 1
)

if not exist "node_modules" (
    echo [frontend] Installing npm dependencies ...
    call npm install
    if errorlevel 1 (
        echo [ERROR] npm install failed.
        pause
        exit /b 1
    )
)

echo.
echo [frontend] Starting Vite dev server at http://localhost:5173 ...
echo.
call npm run dev
popd
endlocal
