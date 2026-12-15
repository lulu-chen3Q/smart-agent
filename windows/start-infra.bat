@echo off
rem ============================================================
rem  Start local infrastructure: PostgreSQL + Qdrant + Redis
rem  Edit the paths below if your infra lives elsewhere.
rem ============================================================
chcp 65001 >nul
set "PG_BIN=D:\infra\pg16\bin"
set "PGDATA=D:\infra\pgdata"
set "QDRANT_DIR=D:\infra\qdrant"
set "QDRANT_EXE=D:\infra\qdrant\qdrant.exe"

echo [infra] Checking PostgreSQL (5432) ...
netstat -ano | findstr ":5432 " | findstr "LISTENING" >nul 2>&1
if not errorlevel 1 (
    echo [infra] PostgreSQL already running.
    goto :qdrant
)
if not exist "%PG_BIN%\pg_ctl.exe" (
    echo [infra][WARN] pg_ctl.exe not found at %PG_BIN%, skip PostgreSQL.
    goto :qdrant
)
echo [infra] Starting PostgreSQL ...
"%PG_BIN%\pg_ctl.exe" -D "%PGDATA%" -l "%PGDATA%\server.log" -o "-p 5432" start
ping -n 3 127.0.0.1 >nul

:qdrant
echo [infra] Checking Qdrant (6333) ...
curl.exe -s -o NUL http://localhost:6333/healthz >nul 2>&1
if not errorlevel 1 (
    echo [infra] Qdrant already running.
    goto :redis
)
if not exist "%QDRANT_EXE%" (
    echo [infra][WARN] qdrant.exe not found at %QDRANT_EXE%, skip Qdrant.
    goto :redis
)
echo [infra] Starting Qdrant ...
start "" /D "%QDRANT_DIR%" "%QDRANT_EXE%"
ping -n 4 127.0.0.1 >nul

:redis
echo [infra] Checking Redis (6379) ...
netstat -ano | findstr ":6379 " | findstr "LISTENING" >nul 2>&1
if not errorlevel 1 (
    echo [infra] Redis already running.
    goto :done
)
echo [infra] Starting Redis service ...
net start Redis >nul 2>&1
if errorlevel 1 echo [infra][WARN] Could not start Redis service. Start it manually.

:done
echo [infra] Infrastructure ready.
exit /b 0
