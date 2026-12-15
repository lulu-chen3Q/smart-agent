@echo off
rem ============================================================
rem  Stop frontend, backend, Qdrant and PostgreSQL.
rem  The Redis Windows service is left running.
rem ============================================================
chcp 65001 >nul
setlocal
set "PG_BIN=D:\infra\pg16\bin"
set "PGDATA=D:\infra\pgdata"

echo [stop] Frontend (vite/node) ...
powershell -NoProfile -Command "$procs = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'vite' -and $_.CommandLine -match 'node' }; foreach ($p in $procs) { try { taskkill /F /T /PID $p.ProcessId 2>$null | Out-Null } catch {} }" >nul 2>&1

echo [stop] Backend (uvicorn) ...
powershell -NoProfile -Command "$procs = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'uvicorn' -and $_.CommandLine -match 'app.main' }; foreach ($p in $procs) { try { taskkill /F /T /PID $p.ProcessId 2>$null | Out-Null } catch {} }" >nul 2>&1
powershell -NoProfile -Command "Start-Sleep -Milliseconds 800; $procs = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'uvicorn' -and $_.CommandLine -match 'app.main' }; foreach ($p in $procs) { try { taskkill /F /T /PID $p.ProcessId 2>$null | Out-Null } catch {} }" >nul 2>&1

rem Fallback: free the ports no matter which process holds them.
for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":5173 " ^| findstr "LISTENING"') do taskkill /F /T /PID %%p >nul 2>&1
for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8000 " ^| findstr "LISTENING"') do taskkill /F /T /PID %%p >nul 2>&1

echo [stop] Qdrant ...
taskkill /F /IM qdrant.exe >nul 2>&1

echo [stop] PostgreSQL ...
if exist "%PG_BIN%\pg_ctl.exe" "%PG_BIN%\pg_ctl.exe" -D "%PGDATA%" stop -m fast >nul 2>&1

echo [stop] Done.
endlocal
