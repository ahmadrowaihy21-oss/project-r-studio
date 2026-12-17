param(
    [string]$ProjectId = "ROW07_THE_ARRIVAL_V1",
    [ValidateSet("preview", "final_review")]
    [string]$StageMode = "final_review",
    [int]$Samples = 6
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Py = Join-Path $Root ".venv\Scripts\python.exe"
$Runner = Join-Path $Root "ai-production-team\run_row07_production.py"

Write-Output "Launching ROW-07 — THE ARRIVAL ($ProjectId | mode=$StageMode | samples=$Samples)..."
& $Py $Runner --project-id $ProjectId --stage-mode $StageMode --samples $Samples
if ($LASTEXITCODE -ne 0) {
    throw "ROW-07 showcase run failed with exit code $LASTEXITCODE"
}
Write-Output "ROW-07 showcase completed cleanly."
