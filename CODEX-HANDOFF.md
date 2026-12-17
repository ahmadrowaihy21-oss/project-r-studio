# CODEX-HANDOFF — ROW GEN STUDIO | AI Production Team V1.0

## 1. Git Worktree, Branch & Commit Lineage
- **Main Repository (Codex Tree — Untouched)**: `C:\Users\ahmad\OneDrive\Documents\ChatGPT\PROJECT R STUDIO` (`main`)
- **Isolated Antigravity Worktree**: `C:\Users\ahmad\CODES\row-gen-ai-production-team`
- **Branch**: `feature/antigravity-ai-production-team`
- **Base Commit (`main`)**: `edc16d6` (`Use projectr sender for studio request emails`)
- **Latest Commit**: Recorded on `origin/feature/antigravity-ai-production-team` (verified local == remote SHA via `git rev-parse HEAD` & `git ls-remote`).
- **Protection Verified**:
  - Zero edits to `public/`, `netlify/`, `netlify.toml`, `package.json`, `tests/service-request.test.mjs`, `ROW-GEN-Production/`, `ROW_MOTION_STUDIO/`, or `row-liquid-morph-engine/`.
  - No force push; no auto-merge into `main`; ROWAIHY Code Sync global settings untouched.
  - Heavy runtime outputs, SQLite DBs, `.venv/`, logs, and large frame sequences are excluded via `.gitignore`.

## 2. Added & Updated Files
- **Orchestrator & 10 Agents (`ai-production-team/`)**:
  - `schemas/*.schema.json` (4 JSON Schema Draft 2020-12 files: `task-contract`, `agent-definition`, `production-workflow`, `quality-report`)
  - `orchestrator/{__init__,config,schema_validator,storage,event_bus,resources,model_router,evolution_engine,engine_probes,agents,engine,server,acceptance}.py`
  - `blender_scripts/row07_production.py` (6 headless Blender 4.5 production subcommands)
  - `ui/{index.html,styles.css,app.js}` (22-page bilingual Arabic RTL / English LTR dark responsive Control Room)
  - `tests/{test_orchestrator_acceptance.py,test_ui_e2e.mjs}`
  - `run_row07_production.py`, `run_acceptance_ledger.py`
- **Root Registries & Documentation**:
  - `README.md` (original preserved + appendix appended), `ARCHITECTURE.md`, `AGENTS.md`, `INSTALLATION.md`, `INTEGRATION-MATRIX.md`
  - `AI-TEAM-REGISTRY.json`, `MODEL-REGISTRY.json`, `ENGINE-REGISTRY.json`, `RESOURCE-PROFILES.json`, `PRODUCTION-WORKFLOW.json`, `QUALITY-RULES.json`, `TEST-RESULTS.json`
  - `CODEX-HANDOFF.md`, `KNOWN-ISSUES.md`, `ROADMAP.md`, `FINAL-REPORT-AR.md`
- **Windows PowerShell Scripts (Root)**:
  - `Start-ROW-Production.ps1`, `Stop-ROW-Production.ps1`, `Test-ROW-Production.ps1`, `Check-ROW-Health.ps1`, `Run-ROW07-Showcase.ps1`

## 3. Integration Contracts & Shared Locks
| Interface | Endpoint / Path | Contract |
|---|---|---|
| **ROW AI Production Control Room** | `http://127.0.0.1:8820` | REST `/api/{health,overview,agents,productions,models,engines,skills,evolution,resources,assets,quality,logs,acceptance,file}` + SSE `/api/events/stream` |
| **ROW MOTION Studio** | `http://127.0.0.1:8808/api/health` | Read-only health monitoring |
| **ROW Render Lab (`ROW-GEN-Production`)** | `http://127.0.0.1:8810/api/health` | Read-only health monitoring |
| **Shared GPU Heavy Lock** | `C:\Users\ahmad\CODES\ROW_MOTION_STUDIO\Data\heavy-operation.lock` | Windows byte-0 `msvcrt.locking(LK_NBLCK, 1)`; defers & retries cleanly if Codex holds the lock (observed live during `04_environment`!) |
| **ROWAIHY MIND (Expected Future Contract)** | `POST /api/mind/query` & `POST /api/mind/store` | Documented in `ARCHITECTURE.md`; local `shared_memory` + `EvolutionEngine` currently serve this role |

## 4. Dependencies
- Python `3.14.7` isolated worktree `.venv` referencing verified `C:\Users\ahmad\CODES\ROW_MOTION_STUDIO\.venv\Lib\site-packages` via `.pth` (`fastapi 0.168.1`, `uvicorn 0.58.0`, `pydantic 2.14.4`, `cv2 5.1.0`, `PIL 13.0.0`, `numpy 2.5.5`, `pxr 0.26.11`, `pytest 9.2.0`, `httpx 0.29.0`).
- Blender `4.5.11 LTS`, FFmpeg/FFprobe `9.1`, Node.js (with Playwright from `ROW_MOTION_STUDIO\Studio\node_modules\playwright` using local Chrome/Edge channel).

## 5. Restart, Test & Rollback Commands
```powershell
cd C:\Users\ahmad\CODES\row-gen-ai-production-team

# Start / Check / Stop Control Room (only stops owned PID on 8820)
powershell -ExecutionPolicy Bypass -File .\Start-ROW-Production.ps1
powershell -ExecutionPolicy Bypass -File .\Check-ROW-Health.ps1
powershell -ExecutionPolicy Bypass -File .\Stop-ROW-Production.ps1

# Run full automated regression + acceptance tests
powershell -ExecutionPolicy Bypass -File .\Test-ROW-Production.ps1
node .\ai-production-team\tests\test_ui_e2e.mjs

# Re-run ROW-07 showcase (reuses healthy frames automatically)
powershell -ExecutionPolicy Bypass -File .\Run-ROW07-Showcase.ps1 -StageMode final_review

# Safe Rollback (if Codex wishes to discard this worktree without affecting main)
# git -C "C:\Users\ahmad\OneDrive\Documents\ChatGPT\PROJECT R STUDIO" worktree remove C:\Users\ahmad\CODES\row-gen-ai-production-team
# git -C "C:\Users\ahmad\OneDrive\Documents\ChatGPT\PROJECT R STUDIO" branch -D feature/antigravity-ai-production-team
```

## 6. Potential Merge / Conflict Points
- `README.md` (appendix appended at bottom) and `.gitignore` (runtime ignores appended at bottom): trivial clean merge.
- All other files are net-new paths; zero overlap with `public/`, `netlify/`, or `tests/service-request.test.mjs`.

## 7. Remaining Work Handed Off to Codex / Owner
1. **Owner Creative & Identity Review**: Inspect `ROW07_THE_ARRIVAL_1080p_24fps.mp4` and explicitly Approve or Reject inside Control Room (`http://127.0.0.1:8820`).
2. **Unreal Engine 5.9 Live MRQ Bridge**: Wire optional UE 5.9 DX11 MRQ dispatch inside `ai-render-manager` once host RAM budget allows running UE alongside Codex.
3. **Visual Polish (V1.1)**: Tighten Shot 04 85mm DoF focus (`f/5.6`), replace opaque logo plate with transparent PNG, add IK foot-pinning / consented mocap FBX, and evaluate local quantized Ollama LLM/VLM (4–5 GB class) + live ROWAIHY MIND binding.
4. **PR Review & Merge**: Review Draft PR on `feature/antigravity-ai-production-team` before any merge into `main`.
