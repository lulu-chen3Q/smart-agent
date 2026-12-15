# Build native .exe launchers for the frontend/backend start scripts.
# Uses the C# compiler that ships with .NET Framework 4.x (no SDK needed).
# Usage:  powershell -ExecutionPolicy Bypass -File windows\build-exe.ps1

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$launcher  = Join-Path $scriptDir "Launcher.cs"

$candidates = @(
    (Join-Path $env:WINDIR "Microsoft.NET\Framework64\v4.0.30319\csc.exe"),
    (Join-Path $env:WINDIR "Microsoft.NET\Framework\v4.0.30319\csc.exe")
)
$csc = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $csc) {
    throw "csc.exe (.NET Framework 4.x) not found. Cannot build .exe launchers."
}

$targets = @("start-all", "start-backend", "start-frontend", "stop-all")
foreach ($name in $targets) {
    $bat = Join-Path $scriptDir "$name.bat"
    if (-not (Test-Path $bat)) {
        Write-Warning "Skip $name - $bat not found"
        continue
    }
    $out = Join-Path $scriptDir "$name.exe"
    & $csc /nologo /target:exe "/out:$out" $launcher
    if ($LASTEXITCODE -ne 0) { throw "Failed to compile $out" }
    Write-Host "Built $out"
}

Write-Host "All launchers built in $scriptDir"
