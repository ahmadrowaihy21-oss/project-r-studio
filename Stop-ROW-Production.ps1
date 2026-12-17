$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $Root "ai-production-team\runtime\orchestrator.pid"

if (-not (Test-Path $PidFile)) {
    Write-Output "No owned orchestrator PID file found ($PidFile). Nothing stopped."
    exit 0
}

$pidRaw = (Get-Content $PidFile -ErrorAction SilentlyContinue | Select-Object -First 1).Trim()
if ($pidRaw -notmatch '^\d+$') {
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
    Write-Output "Invalid PID file cleared."
    exit 0
}

$targetPid = [int]$pidRaw
$proc = Get-CimInstance Win32_Process -Filter "ProcessId = $targetPid" -ErrorAction SilentlyContinue
if ($null -eq $proc) {
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
    Write-Output "Owned process PID $targetPid is already exited. PID file cleaned."
    exit 0
}

# Safety guard: ONLY stop if command line confirms it is THIS worktree's orchestrator.server!
if ($proc.CommandLine -notmatch 'orchestrator\.server') {
    throw "Refusing to stop PID ${targetPid}: command line does not match owned orchestrator.server ($($proc.CommandLine))"
}

Stop-Process -Id $targetPid -Force -ErrorAction Stop
Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
Write-Output "Stopped owned ROW AI Production Orchestrator process PID $targetPid safely. Sibling labs (8808/8810) and Codex untouched."
