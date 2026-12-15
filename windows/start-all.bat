@echo off
rem ============================================================
rem  One-click start: infra + backend window + frontend window
rem ============================================================
chcp 65001 >nul
pushd "%~dp0"

call start-infra.bat

echo [all] Opening backend window ...
start "Ecom Backend :8000" cmd /k ""%~dp0start-backend.bat""

echo [all] Opening frontend window ...
start "Ecom Frontend :5173" cmd /k ""%~dp0start-frontend.bat""

echo [all] Waiting for services to come up ...
ping -n 8 127.0.0.1 >nul

start "" http://localhost:5173
popd
endlocal
