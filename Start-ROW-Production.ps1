param(
    [int]$Port = 8820,
    [switch]$OpenBrowser
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Py = Join-Path $Root ".venv\Scripts\python.exe"
$RuntimeDir = Join-Path $Root "ai-production-team\runtime"
$PidFile = Join-Path $RuntimeDir "orchestrator.pid"
$LogOut = Join-Path $RuntimeDir "server-stdout.log"
$LogErr = Join-Path $RuntimeDir "server-stderr.log"

New-Item -ItemType Directory -Force -Path $RuntimeDir | Out-Null

if (-not (Test-Path $Py)) {
    throw "Isolated Python venv not found at $Py"
}

if (Test-Path $PidFile) {
    $oldPid = (Get-Content $PidFile -ErrorAction SilentlyContinue | Select-Object -First 1).Trim()
    if ($oldPid -match '^\d+$' -and (Get-Process -Id ([int]$oldPid) -ErrorAction SilentlyContinue)) {
        Write-Output "ROW AI Production Control Room already running (PID $oldPid) on http://127.0.0.1:$Port"
        exit 0
    }
}

$env:PYTHONPATH = Join-Path $Root "ai-production-team"
$proc = Start-Process -FilePath $Py `
    -ArgumentList @("-m", "orchestrator.server", "--host", "127.0.0.1", "--port", "$Port") `
    -WorkingDirectory $Root `
    -RedirectStandardOutput $LogOut `
    -RedirectStandardError $LogErr `
    -WindowStyle Hidden `
    -PassThru

Set-Content -Path $PidFile -Value $proc.Id -Encoding ASCII

$healthy = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Milliseconds 500
    try {
        $resp = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$Port/api/health" -TimeoutSec 2
        if ($resp.StatusCode -eq 200) {
            $healthy = $true
            break
        }
    } catch {}
}

if (-not $healthy) {
    throw "Orchestrator failed health check on http://127.0.0.1:$Port. Check $LogErr"
}

Write-Output "ROW AI Production Control Room started (PID $($proc.Id)) -> http://127.0.0.1:$Port"
if ($OpenBrowser) {
    Start-Process "http://127.0.0.1:$Port"
}
