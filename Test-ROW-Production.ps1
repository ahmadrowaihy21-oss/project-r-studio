$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Py = Join-Path $Root ".venv\Scripts\python.exe"

Write-Output "=== 1. Baseline PROJECT R STUDIO Tests & Build ==="
Push-Location $Root
node --test tests/service-request.test.mjs
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "Baseline npm test failed" }
node --check public/contact.js
node --check netlify/functions/service-request.mjs
node --check netlify/functions/contact-config.mjs
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "Baseline syntax check failed" }
Pop-Location

Write-Output "=== 2. ROW AI Production Team Pytest Acceptance Suite ==="
& $Py -m pytest (Join-Path $Root "ai-production-team\tests\test_orchestrator_acceptance.py") -v
if ($LASTEXITCODE -ne 0) { throw "Pytest acceptance suite failed" }

Write-Output "ALL AUTOMATED TESTS PASSED."
