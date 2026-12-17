param(
    [int]$Port = 8820
)
$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Py = Join-Path $Root ".venv\Scripts\python.exe"

Write-Output "=== ROW GEN STUDIO | AI Production Health Check ==="
Write-Output "Host: $env:COMPUTERNAME | Worktree: $Root"

& $Py -c "import sys; sys.path.insert(0, r'$Root\ai-production-team'); from orchestrator.resources import ResourceManager; import json; rm=ResourceManager(); snap=rm.snapshot(); print(json.dumps({'snapshot':snap,'effective_profile':rm.effective_profile(snap)}, indent=2))"

foreach ($ep in @(
    @{ Name="ROW AI Production Control Room (8820)"; Url="http://127.0.0.1:$Port/api/health" },
    @{ Name="ROW Render Lab / ROW-GEN-Production (8810)"; Url="http://127.0.0.1:8810/api/health" },
    @{ Name="ROW MOTION Studio (8808)"; Url="http://127.0.0.1:8808/api/health" }
)) {
    try {
        $r = Invoke-WebRequest -UseBasicParsing -Uri $ep.Url -TimeoutSec 2
        Write-Output "[OK] $($ep.Name) -> HTTP $($r.StatusCode)"
    } catch {
        Write-Output "[DOWN/UNREACHABLE] $($ep.Name) -> $($_.Exception.Message)"
    }
}
