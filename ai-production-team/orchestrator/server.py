"""
Loopback-only FastAPI server (127.0.0.1:8820) for ROW AI Production Orchestrator
and AI Production Control Room UI.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import signal
import sys
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from .agents import AGENT_DEFINITIONS
from .config import (
    OUTPUTS_DIR,
    PID_FILE,
    ROW_GEN_PRODUCTION_API,
    ROW_MOTION_API,
    SERVER_HOST,
    SERVER_PORT,
    UI_DIR,
    WORKTREE_ROOT,
    ensure_dirs,
)
from .engine import ProductionOrchestrator
from .engine_probes import run_all_engine_probes
from .resources import RESOURCE_PROFILES
from .schema_validator import SchemaValidationError


def create_app(db_path: Path | None = None, outputs_dir: Path | None = None) -> FastAPI:
    ensure_dirs()
    orch = ProductionOrchestrator(db_path=db_path, outputs_dir=outputs_dir)
    app = FastAPI(title="ROW GEN STUDIO | AI Production Control Room", version="1.0.0")
    app.state.orch = orch

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:8820", "http://localhost:8820"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    def _on_startup() -> None:
        orch.start_worker()

    @app.on_event("shutdown")
    def _on_shutdown() -> None:
        orch.stop_worker(timeout=5.0)

    # --- Health & System Telemetry ---
    @app.get("/api/health")
    def health() -> dict[str, Any]:
        snap = orch.resources.snapshot()
        return {
            "status": "running",
            "service": "ROW AI Production Orchestrator",
            "version": "1.0.0",
            "host": SERVER_HOST,
            "port": SERVER_PORT,
            "worktree": str(WORKTREE_ROOT),
            "db_path": str(orch.store.db_path),
            "resources": snap,
            "effective_profile": orch.resources.effective_profile(snap),
            "agents_registered": len(AGENT_DEFINITIONS),
            "projects_count": len(orch.store.list_projects()),
            "sibling_labs": {"row_motion": ROW_MOTION_API, "row_gen_production": ROW_GEN_PRODUCTION_API},
        }

    @app.get("/api/overview")
    def overview() -> dict[str, Any]:
        snap = orch.resources.snapshot()
        projects = orch.store.list_projects()
        tasks = orch.store.list_tasks()
        qc = orch.store.list_quality_reports()
        tickets = orch.store.list_repair_tickets()
        assets = orch.store.list_assets()
        ledger = orch.store.list_acceptance_items()
        passed_acc = sum(1 for x in ledger if x["status"] == "PASSED")
        return {
            "health": "healthy",
            "resources": snap,
            "effective_profile": orch.resources.effective_profile(snap),
            "resource_profiles": RESOURCE_PROFILES,
            "counts": {
                "agents": len(AGENT_DEFINITIONS),
                "projects": len(projects),
                "tasks_total": len(tasks),
                "tasks_completed": sum(1 for t in tasks if t["status"] in {"completed", "approved"}),
                "tasks_running": sum(1 for t in tasks if t["status"] == "running"),
                "tasks_needs_review": sum(1 for t in tasks if t["status"] == "needs_review"),
                "assets": len(assets),
                "quality_reports": len(qc),
                "open_repair_tickets": sum(1 for tk in tickets if tk["status"] == "open"),
                "acceptance_passed": passed_acc,
                "acceptance_total": len(ledger),
            },
            "projects": projects,
            "agents": orch.get_agent_telemetry(),
            "recent_events": orch.store.list_events(limit=40),
        }

    # --- Agents ---
    @app.get("/api/agents")
    def list_agents() -> dict[str, Any]:
        return {"agents": orch.get_agent_telemetry()}

    # --- Productions & 11 Control Actions ---
    @app.get("/api/productions")
    def list_productions() -> dict[str, Any]:
        projects = orch.store.list_projects()
        out = []
        for p in projects:
            tasks = orch.store.list_tasks(p["project_id"])
            out.append({**p, "tasks": tasks, "shared_memory": orch.store.get_shared_memory(p["project_id"])})
        return {"productions": out}

    @app.post("/api/productions")
    async def create_production(request: Request) -> dict[str, Any]:
        body = await request.json()
        try:
            return orch.create_production(
                title=str(body.get("title", "")),
                brief=str(body.get("brief", "")),
                stage_mode=str(body.get("stage_mode", "preview")),
                project_id=body.get("project_id"),
                settings=body.get("settings"),
                custom_tasks=body.get("custom_tasks"),
            )
        except (ValueError, SchemaValidationError) as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/api/productions/{project_id}")
    def get_production(project_id: str) -> dict[str, Any]:
        proj = orch.store.get_project(project_id)
        if not proj:
            raise HTTPException(status_code=404, detail="Project not found")
        return {
            "project": proj,
            "tasks": orch.store.list_tasks(project_id),
            "assets": orch.store.list_assets(project_id),
            "quality_reports": orch.store.list_quality_reports(project_id),
            "repair_tickets": orch.store.list_repair_tickets(project_id),
            "shared_memory": orch.store.get_shared_memory(project_id),
            "events": orch.store.list_events(limit=80, project_id=project_id),
        }

    @app.post("/api/productions/{project_id}/{action}")
    async def production_action(project_id: str, action: str, request: Request) -> dict[str, Any]:
        try:
            body = await request.json()
        except Exception:
            body = {}
        try:
            if action == "start":
                return orch.start_production(project_id)
            if action == "pause":
                return orch.pause_production(project_id)
            if action == "resume":
                return orch.resume_production(project_id)
            if action == "stop":
                return orch.stop_production(project_id)
            if action == "retry":
                tid = body.get("task_id")
                if not tid:
                    # Retry first failed/needs_review/stopped task
                    tasks = orch.store.list_tasks(project_id)
                    target = next((t for t in tasks if t["status"] in {"needs_review", "failed", "stopped", "deferred"}), None)
                    if not target:
                        raise ValueError("No retryable task found")
                    tid = target["task_id"]
                return {"task": orch.retry_task(tid)}
            if action == "review":
                return orch.review_production(project_id)
            if action == "approve":
                return orch.approve_production(project_id, reviewer=str(body.get("reviewer", "owner")), notes=str(body.get("notes", "")))
            if action == "reject":
                return orch.reject_production(project_id, reason=str(body.get("reason", "Needs revision")), shot_id=str(body.get("shot_id", "ALL")), reviewer=str(body.get("reviewer", "owner")))
            if action == "regenerate":
                tasks = orch.store.list_tasks(project_id)
                start_tid = body.get("task_id") or (tasks[0]["task_id"] if tasks else "")
                return orch.regenerate_from_task(project_id, start_tid, reason=str(body.get("reason", "manual_regenerate")))
            if action == "export":
                return orch.export_package(project_id)
            raise HTTPException(status_code=404, detail=f"Unknown action: {action}")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        except (ValueError, SchemaValidationError) as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    # --- Models, Engines, Skills, Evolution, Resources, QC, Logs, Acceptance ---
    @app.get("/api/models")
    def list_models() -> dict[str, Any]:
        return {"models": orch.router.list_models()}

    @app.post("/api/models/unload")
    def unload_models() -> dict[str, Any]:
        evicted = orch.router.unload_unused(idle_seconds=0.0)
        return {"evicted": evicted}

    @app.get("/api/engines")
    def get_engines() -> dict[str, Any]:
        reg_file = WORKTREE_ROOT / "ENGINE-REGISTRY.json"
        if reg_file.is_file():
            return json.loads(reg_file.read_text(encoding="utf-8"))
        return run_all_engine_probes(orch.outputs_dir / "_live_probes")

    @app.post("/api/engines/probe")
    def trigger_engine_probe() -> dict[str, Any]:
        return run_all_engine_probes(orch.outputs_dir / "_live_probes")

    @app.get("/api/skills")
    def list_skills() -> dict[str, Any]:
        return {"skills": orch.evolution.list_skills_library()}

    @app.get("/api/evolution")
    def list_evolution() -> dict[str, Any]:
        return {
            "learning_mode_note": orch.evolution.LEARNING_MODE_NOTE,
            "is_model_retraining": False,
            "records": orch.store.list_evolution_records(),
        }

    @app.post("/api/evolution/propose")
    async def propose_evolution(request: Request) -> dict[str, Any]:
        body = await request.json()
        return orch.evolution.propose_improvement(
            title=str(body.get("title", "Untitled Improvement")),
            target_component=str(body.get("target_component", "render_pipeline")),
            proposed_change=body.get("proposed_change", {}),
            rollback_plan=str(body.get("rollback_plan", "Revert setting to previous profile")),
            validation_test=str(body.get("validation_test", "pytest ai-production-team/tests")),
        )

    @app.get("/api/resources")
    def get_resources() -> dict[str, Any]:
        snap = orch.resources.snapshot()
        return {"snapshot": snap, "effective_profile": orch.resources.effective_profile(snap), "profiles": RESOURCE_PROFILES}

    @app.post("/api/resources/mode")
    async def set_resource_mode(request: Request) -> dict[str, Any]:
        body = await request.json()
        try:
            prof = orch.resources.set_mode(str(body.get("mode", "AUTO")))
            orch.bus.publish("resources.mode_changed", {"mode": orch.resources.active_mode})
            return {"active_mode": orch.resources.active_mode, "effective_profile": prof}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/api/assets")
    def list_assets() -> dict[str, Any]:
        return {"assets": orch.store.list_assets()}

    @app.get("/api/quality")
    def list_quality() -> dict[str, Any]:
        return {
            "reports": orch.store.list_quality_reports(),
            "repair_tickets": orch.store.list_repair_tickets(),
        }

    @app.get("/api/logs")
    def list_logs(limit: int = 120) -> dict[str, Any]:
        return {"events": orch.store.list_events(limit=min(limit, 500))}

    @app.get("/api/acceptance")
    def list_acceptance() -> dict[str, Any]:
        test_res = WORKTREE_ROOT / "TEST-RESULTS.json"
        if test_res.is_file():
            return json.loads(test_res.read_text(encoding="utf-8"))
        return {"items": orch.store.list_acceptance_items()}

    # Safe artifact media viewer strictly confined to outputs_dir
    @app.get("/api/file")
    def serve_output_file(path: str) -> FileResponse:
        target = Path(path).resolve()
        allowed_roots = [orch.outputs_dir.resolve(), WORKTREE_ROOT.resolve()]
        if not any(str(target).startswith(str(r)) for r in allowed_roots) or not target.is_file():
            raise HTTPException(status_code=404, detail="Artifact file not found or outside allowed root")
        return FileResponse(target)

    # Server-Sent Events stream for live dashboard updates
    @app.get("/api/events/stream")
    async def event_stream():
        q = orch.bus.subscribe()

        async def gen():
            try:
                yield f"data: {json.dumps({'event_type': 'connected'})}\n\n"
                while True:
                    try:
                        ev = await asyncio.to_thread(q.get, True, 15.0)
                        yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
                    except Exception:
                        yield ": keepalive\n\n"
            finally:
                orch.bus.unsubscribe(q)

        return StreamingResponse(gen(), media_type="text/event-stream")

    # Serve AI Production Control Room UI
    if UI_DIR.is_dir():
        app.mount("/ui", StaticFiles(directory=str(UI_DIR)), name="ui")

    @app.get("/", response_class=HTMLResponse)
    def root_ui() -> HTMLResponse:
        index_html = UI_DIR / "index.html"
        if not index_html.is_file():
            return HTMLResponse("<h1>ROW AI Production Control Room UI not built yet</h1>", status_code=503)
        return HTMLResponse(index_html.read_text(encoding="utf-8"))

    return app


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=SERVER_HOST)
    parser.add_argument("--port", type=int, default=SERVER_PORT)
    args = parser.parse_args()

    ensure_dirs()
    PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    try:
        app = create_app()
        uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    finally:
        if PID_FILE.is_file() and PID_FILE.read_text(encoding="utf-8").strip() == str(os.getpid()):
            PID_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
