# ROW GEN STUDIO | AI Production Team V1.0 — Architecture

## 1. System Overview & Isolation Boundaries

`ROW GEN STUDIO | AI Production Team V1.0` runs as an isolated multi-agent film production system inside a dedicated Git Worktree (`feature/antigravity-ai-production-team`) off `PROJECT R STUDIO` (`main` @ `edc16d6`), preserving Codex's active repository tree, `ROW_MOTION_STUDIO` (`127.0.0.1:8808`), and `ROW-GEN-Production` (`127.0.0.1:8810`).

| Subsystem | Port / Location | Ownership & Isolation |
|---|---|---|
| **ROW AI Production Orchestrator & Control Room** | `http://127.0.0.1:8820` | Antigravity worktree (`C:\Users\ahmad\CODES\row-gen-ai-production-team`), isolated SQLite DB (`ai-production-team/runtime/orchestrator.sqlite`), isolated outputs & cache |
| **ROW MOTION Studio** | `http://127.0.0.1:8808` | Preserved sibling lab (`C:\Users\ahmad\CODES\ROW_MOTION_STUDIO`), probed read-only via `/api/health` |
| **ROW Render Lab / ROW-GEN-Production** | `http://127.0.0.1:8810` | Preserved sibling lab under `PROJECT R STUDIO\ROW-GEN-Production`, probed read-only via `/api/health` |
| **Shared GPU Heavy-Operation Lock** | `C:\Users\ahmad\CODES\ROW_MOTION_STUDIO\Data\heavy-operation.lock` | Windows byte-0 `msvcrt` non-blocking lock coordinated across all heavy Blender/GPU jobs so Codex and user workloads are never interrupted |
| **Canonical Assets (Read-Only)** | `Downloads/ROW-Connect-07/ROW-07/ABO7MEED-07.blend` & `Downloads/ROW GEN/ROW-GEN-STUDIO-Logo.png` | SHA256 verified at intake; all edits operate strictly on versioned copies inside `ai-production-team/outputs/<project_id>/` |

## 2. Core Components (`ai-production-team/orchestrator/`)

1. **JSON Schema Contracts (`schemas/*.schema.json` + `schema_validator.py`)**
   - Draft 2020-12 contracts for `task-contract`, `agent-definition`, `production-workflow`, and `quality-report`.
   - Every task contract requires `project_id`, `shot_id`, `task_id`, `agent_id`, `dependencies`, `input_versions`, `settings`, `status`, `attempt`, `timestamps`, `outputs`, `checksums`, `evidence`, `error` and is validated on **both dispatch and receipt**.
2. **Persistent DAG Queue & Memory (`storage.py`, `engine.py`, `event_bus.py`)**
   - WAL-mode SQLite persistence with automatic restart recovery (`recover_interrupted_tasks()`).
   - Shared project memory (`shared_memory` table) paired with strictly isolated per-agent context (`agent_contexts` table).
   - SHA256 input-signature deduplication preventing duplicate execution for identical inputs/settings.
   - Bounded auto-retry policy (**max 2 automatic retries**), escalating persistent errors or missing assets to `needs_review`.
   - Selective downstream invalidation (`regenerate_from_task`) re-running ONLY the modified stage and its dependents.
   - Real-time Event Bus persisted to `events` table and streamed to Control Room via Server-Sent Events (`/api/events/stream`).
3. **10-Agent Production Team (`agents.py` + `blender_scripts/row07_production.py`)**
   - `ai-director` → `ai-character-artist` → `ai-animation-engineer` → `ai-environment-artist` → `ai-cinematographer` → `ai-vfx-artist` → `ai-render-manager` → `ai-video-editor` → `ai-quality-inspector` + parallel `ai-pipeline-engineer`.
   - Every agent executes real local tools (Blender 4.5, OpenUSD `pxr` 26.11, FFmpeg/FFprobe 9.1, OpenCV 5.1, PIL, NumPy WAV synthesizer) and emits SHA256-tracked evidence.
4. **Local-First Model Router (`model_router.py`)**
   - Covers 13 capability domains (local LLM, VLM, image gen, video gen, motion gen, 3D gen, STT, TTS, segmentation, depth, pose, optical flow, upscaling).
   - Enforces per-agent capability authorization, shared model pool with isolated session contexts, license/VRAM visibility, and unused model eviction.
5. **Resource Manager (`resources.py`)**
   - Five operational modes: `ECO`, `BALANCED`, `PERFORMANCE`, `CINEMATIC`, `AUTO`.
   - Live Windows `GlobalMemoryStatusEx`, `GetSystemTimes`, disk usage, and `nvidia-smi` GPU VRAM/utilization/temperature telemetry.
   - Low-budget deferral gate safely transitions tasks to `deferred` without crashing or starving concurrent Codex work.
6. **ROW Production Evolution Engine (`evolution_engine.py`)**
   - Records errors/solutions, owner rejection reasons, fixed-scene engine benchmarks (EEVEE vs Cycles CPU/CUDA/OptiX), skills library inventory, and reversible improvement proposals requiring test + human review.
   - Explicitly separates deterministic solution retrieval from neural model retraining (`is_model_retraining: false`).
7. **AI Production Control Room (`ui/` + `server.py`)**
   - Dark, responsive, bilingual Arabic (RTL default) + English (LTR) SPA on `http://127.0.0.1:8820`.
   - 22 pages (6 Management, 8 Production, 8 Operations) + all 11 wired actions (`Create Production`, `Start`, `Pause`, `Resume`, `Stop`, `Retry`, `Review`, `Approve`, `Reject`, `Regenerate`, `Export`).

## 3. External Integration Contracts

- **ROW MOTION (`127.0.0.1:8808`) & ROW Render Lab (`127.0.0.1:8810`)**: Consumed via `GET /api/health` and coordinated via `Data/heavy-operation.lock`.
- **ROWAIHY MIND (Required Contract — Service Currently Absent Locally)**:
  - Expected base URL: `http://127.0.0.1:<port>/api/mind/`
  - `POST /api/mind/query` `{ "project_id": "...", "agent_id": "...", "query": "...", "top_k": 5 }` → `{ "results": [{ "doc_id", "score", "excerpt", "source" }] }`
  - `POST /api/mind/store` `{ "project_id": "...", "record_type": "...", "payload": {...} }` → `{ "stored_id": "..." }`
  - Until a live ROWAIHY MIND daemon is deployed, `shared_memory` + `EvolutionEngine.retrieve_solutions()` fulfill this contract locally without simulating external responses.
