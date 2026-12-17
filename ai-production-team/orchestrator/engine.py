"""
ROW AI Production Orchestrator Engine.
Handles DAG scheduling, strict JSON Schema validation on dispatch & receipt,
idempotency deduplication, checkpointing, max-2 auto-retry escalation to human review,
selective dependency invalidation, resource throttling, and all 11 Control Room actions.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import threading
import time
import uuid
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from .agents import AGENT_DEFINITIONS, AGENT_MAP, execute_agent_task, sha256_file
from .config import OUTPUTS_DIR, ensure_dirs
from .event_bus import EventBus
from .evolution_engine import EvolutionEngine
from .model_router import ModelRouter
from .resources import ResourceManager
from .schema_validator import SchemaValidationError, validate_task_contract
from .storage import OrchestratorStore, utc_now


DEFAULT_10_STAGE_DAG: list[dict[str, Any]] = [
    {"suffix": "01_director", "shot_id": "ALL", "agent_id": "ai-director", "deps": []},
    {"suffix": "02_character", "shot_id": "S02", "agent_id": "ai-character-artist", "deps": ["01_director"]},
    {"suffix": "03_animation", "shot_id": "S03", "agent_id": "ai-animation-engineer", "deps": ["02_character"]},
    {"suffix": "04_environment", "shot_id": "S01", "agent_id": "ai-environment-artist", "deps": ["01_director"]},
    {"suffix": "05_cinematography", "shot_id": "ALL", "agent_id": "ai-cinematographer", "deps": ["03_animation", "04_environment"]},
    {"suffix": "06_vfx", "shot_id": "S05", "agent_id": "ai-vfx-artist", "deps": ["05_cinematography"]},
    {"suffix": "07_render", "shot_id": "ALL", "agent_id": "ai-render-manager", "deps": ["06_vfx"]},
    {"suffix": "08_edit", "shot_id": "S06", "agent_id": "ai-video-editor", "deps": ["07_render"]},
    {"suffix": "09_qc", "shot_id": "ALL", "agent_id": "ai-quality-inspector", "deps": ["08_edit"]},
    {"suffix": "10_pipeline", "shot_id": "ALL", "agent_id": "ai-pipeline-engineer", "deps": ["05_cinematography"]},
]


class ProductionOrchestrator:
    def __init__(self, db_path: Path | None = None, outputs_dir: Path | None = None, auto_start_worker: bool = True) -> None:
        ensure_dirs()
        self.auto_start_worker = auto_start_worker
        self.outputs_dir = outputs_dir or OUTPUTS_DIR
        self.outputs_dir.mkdir(parents=True, exist_ok=True)
        self.store = OrchestratorStore(db_path=db_path)
        self.bus = EventBus(persist_fn=self.store.log_event)
        self.resources = ResourceManager()
        self.router = ModelRouter()
        self.evolution = EvolutionEngine(self.store)

        self._worker_lock = threading.RLock()
        self._stop_flag = False
        self._paused_projects: set[str] = set()
        self._stopped_projects: set[str] = set()
        self._worker_thread: threading.Thread | None = None

        # Recover any interrupted 'running' tasks from a prior crash/restart
        recovered = self.store.recover_interrupted_tasks()
        if recovered:
            self.bus.publish("orchestrator.recovered", {"recovered_tasks": recovered})

    def start_worker(self) -> None:
        with self._worker_lock:
            if self._worker_thread and self._worker_thread.is_alive():
                return
            self._stop_flag = False
            self._worker_thread = threading.Thread(target=self._worker_loop, name="row-ai-worker", daemon=True)
            self._worker_thread.start()
            self.bus.publish("orchestrator.worker_started", {"status": "running"})

    def stop_worker(self, timeout: float = 10.0) -> None:
        self._stop_flag = True
        t = self._worker_thread
        if t and t.is_alive():
            t.join(timeout=timeout)
        self.bus.publish("orchestrator.worker_stopped", {"status": "stopped"})

    def create_production(
        self,
        title: str,
        brief: str,
        stage_mode: str = "preview",
        project_id: str | None = None,
        settings: dict[str, Any] | None = None,
        custom_tasks: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        if not title or not title.strip():
            raise ValueError("Production title is required")
        if stage_mode not in {"preview", "final_review"}:
            raise ValueError("stage_mode must be 'preview' or 'final_review'")

        pid = project_id or f"ROW07_{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:4]}"
        proj_settings = dict(settings or {})
        proj_settings["stage_mode"] = stage_mode
        proj = self.store.create_project(
            project_id=pid,
            title=title.strip(),
            brief=brief.strip() or title.strip(),
            stage_mode=stage_mode,
            settings=proj_settings,
            metadata={"run_dir": str(self.outputs_dir / pid)},
        )

        # Build tasks from custom_tasks or canonical 10-agent DAG
        created_tasks: list[dict[str, Any]] = []
        if custom_tasks is not None:
            for raw in custom_tasks:
                t = self._build_validated_task(
                    project_id=pid,
                    task_id=raw["task_id"],
                    shot_id=raw.get("shot_id", "S01"),
                    agent_id=raw["agent_id"],
                    dependencies=raw.get("dependencies", []),
                    input_versions=raw.get("input_versions", {"brief": "v1"}),
                    settings={**proj_settings, **raw.get("settings", {})},
                )
                created_tasks.append(self.store.save_task(t, max_retries=int(raw.get("max_retries", 2))))
        else:
            for spec in DEFAULT_10_STAGE_DAG:
                tid = f"{pid}__{spec['suffix']}"
                deps = [f"{pid}__{d}" for d in spec["deps"]]
                t = self._build_validated_task(
                    project_id=pid,
                    task_id=tid,
                    shot_id=spec["shot_id"],
                    agent_id=spec["agent_id"],
                    dependencies=deps,
                    input_versions={"brief": "v1", "stage_mode": stage_mode},
                    settings=proj_settings,
                )
                created_tasks.append(self.store.save_task(t, max_retries=2))

        self.bus.publish("production.created", {"title": title, "stage_mode": stage_mode, "task_count": len(created_tasks)}, project_id=pid)
        return {"project": proj, "tasks": created_tasks}

    def _build_validated_task(
        self,
        project_id: str,
        task_id: str,
        shot_id: str,
        agent_id: str,
        dependencies: list[str],
        input_versions: dict[str, str],
        settings: dict[str, Any],
        status: str = "pending",
    ) -> dict[str, Any]:
        now = utc_now()
        task = {
            "project_id": project_id,
            "shot_id": shot_id,
            "task_id": task_id,
            "agent_id": agent_id,
            "dependencies": dependencies,
            "input_versions": input_versions,
            "settings": settings,
            "status": status,
            "attempt": 0,
            "timestamps": {
                "created_at": now,
                "started_at": None,
                "updated_at": now,
                "completed_at": None,
            },
            "outputs": {},
            "checksums": {},
            "evidence": [],
            "error": None,
            "checkpoint": {},
            "progress_pct": 0.0,
        }
        # Strict JSON Schema validation ON DISPATCH
        validate_task_contract(task)
        return task

    # --- 11 Control Room Actions ---
    def start_production(self, project_id: str) -> dict[str, Any]:
        proj = self.store.get_project(project_id)
        if not proj:
            raise KeyError(f"Project not found: {project_id}")
        self._paused_projects.discard(project_id)
        self._stopped_projects.discard(project_id)
        tasks = self.store.list_tasks(project_id)
        for t in tasks:
            if t["status"] in {"pending", "paused", "stopped", "deferred"}:
                t["status"] = "queued"
                t["timestamps"]["updated_at"] = utc_now()
                self.store.save_task(t, max_retries=t["max_retries"])
        proj = self.store.update_project(project_id, status="running")
        if self.auto_start_worker:
            self.start_worker()
        self.bus.publish("production.started", {"status": "running"}, project_id=project_id)
        return {"project": proj, "tasks": self.store.list_tasks(project_id)}

    def pause_production(self, project_id: str) -> dict[str, Any]:
        proj = self.store.get_project(project_id)
        if not proj:
            raise KeyError(f"Project not found: {project_id}")
        self._paused_projects.add(project_id)
        for t in self.store.list_tasks(project_id):
            if t["status"] == "queued":
                t["status"] = "paused"
                t["timestamps"]["updated_at"] = utc_now()
                self.store.save_task(t, max_retries=t["max_retries"])
        proj = self.store.update_project(project_id, status="paused")
        self.bus.publish("production.paused", {"status": "paused"}, project_id=project_id)
        return {"project": proj}

    def resume_production(self, project_id: str) -> dict[str, Any]:
        proj = self.store.get_project(project_id)
        if not proj:
            raise KeyError(f"Project not found: {project_id}")
        self._paused_projects.discard(project_id)
        self._stopped_projects.discard(project_id)
        for t in self.store.list_tasks(project_id):
            if t["status"] in {"paused", "deferred", "pending"}:
                t["status"] = "queued"
                t["timestamps"]["updated_at"] = utc_now()
                self.store.save_task(t, max_retries=t["max_retries"])
        proj = self.store.update_project(project_id, status="running")
        if self.auto_start_worker:
            self.start_worker()
        self.bus.publish("production.resumed", {"status": "running"}, project_id=project_id)
        return {"project": proj}

    def stop_production(self, project_id: str) -> dict[str, Any]:
        proj = self.store.get_project(project_id)
        if not proj:
            raise KeyError(f"Project not found: {project_id}")
        self._stopped_projects.add(project_id)
        self._paused_projects.discard(project_id)
        for t in self.store.list_tasks(project_id):
            if t["status"] in {"queued", "paused", "pending", "deferred"}:
                t["status"] = "stopped"
                t["timestamps"]["updated_at"] = utc_now()
                self.store.save_task(t, max_retries=t["max_retries"])
        proj = self.store.update_project(project_id, status="stopped")
        self.bus.publish("production.stopped", {"status": "stopped"}, project_id=project_id)
        return {"project": proj}

    def retry_task(self, task_id: str) -> dict[str, Any]:
        t = self.store.get_task(task_id)
        if not t:
            raise KeyError(f"Task not found: {task_id}")
        t["status"] = "queued"
        t["error"] = None
        t["attempt"] = 0
        t["timestamps"]["updated_at"] = utc_now()
        self.store.save_task(t, max_retries=t["max_retries"])
        self._paused_projects.discard(t["project_id"])
        self._stopped_projects.discard(t["project_id"])
        self.store.update_project(t["project_id"], status="running")
        if self.auto_start_worker:
            self.start_worker()
        self.bus.publish("task.retried", {"task_id": task_id}, project_id=t["project_id"], task_id=task_id, agent_id=t["agent_id"])
        return t

    def review_production(self, project_id: str) -> dict[str, Any]:
        proj = self.store.get_project(project_id)
        if not proj:
            raise KeyError(f"Project not found: {project_id}")
        tasks = self.store.list_tasks(project_id)
        qc_reports = self.store.list_quality_reports(project_id)
        tickets = self.store.list_repair_tickets(project_id)
        assets = self.store.list_assets(project_id)
        self.bus.publish("production.review_opened", {"qc_count": len(qc_reports)}, project_id=project_id)
        return {
            "project": proj,
            "tasks": tasks,
            "quality_reports": qc_reports,
            "repair_tickets": tickets,
            "assets": assets,
            "human_approval_required": True,
        }

    def approve_production(self, project_id: str, reviewer: str = "owner", notes: str = "") -> dict[str, Any]:
        proj = self.store.get_project(project_id)
        if not proj:
            raise KeyError(f"Project not found: {project_id}")
        meta = dict(proj["metadata"])
        meta["approval"] = {"reviewer": reviewer, "notes": notes, "approved_at": utc_now()}
        proj = self.store.update_project(project_id, human_approval_status="APPROVED", status="approved", metadata=meta)
        for rep in self.store.list_quality_reports(project_id):
            rep["human_approval_status"] = "APPROVED"
            self.store.save_quality_report(rep)
        self.bus.publish("production.approved", {"reviewer": reviewer, "notes": notes}, project_id=project_id)
        return {"project": proj}

    def reject_production(self, project_id: str, reason: str, shot_id: str = "ALL", reviewer: str = "owner") -> dict[str, Any]:
        proj = self.store.get_project(project_id)
        if not proj:
            raise KeyError(f"Project not found: {project_id}")
        if not reason or not reason.strip():
            raise ValueError("Rejection reason is required")
        meta = dict(proj["metadata"])
        meta["rejection"] = {"reviewer": reviewer, "reason": reason, "shot_id": shot_id, "rejected_at": utc_now()}
        proj = self.store.update_project(project_id, human_approval_status="REJECTED", status="rejected", metadata=meta)
        self.evolution.record_rejection(project_id, shot_id, reason, reviewer=reviewer)
        self.bus.publish("production.rejected", {"reason": reason, "shot_id": shot_id}, project_id=project_id)
        return {"project": proj}

    def regenerate_from_task(self, project_id: str, start_task_id: str, reason: str = "asset_updated") -> dict[str, Any]:
        """Selective dependency invalidation: ONLY re-run start_task_id and its downstream dependents!"""
        tasks = self.store.list_tasks(project_id)
        by_id = {t["task_id"]: t for t in tasks}
        if start_task_id not in by_id:
            raise KeyError(f"Task not found: {start_task_id}")

        # BFS downstream dependents
        affected: set[str] = {start_task_id}
        changed = True
        while changed:
            changed = False
            for t in tasks:
                if t["task_id"] not in affected and any(d in affected for d in t["dependencies"]):
                    affected.add(t["task_id"])
                    changed = True

        unaffected: list[str] = [t["task_id"] for t in tasks if t["task_id"] not in affected]
        bump_tag = f"regen_{int(time.time())}"
        for tid in affected:
            t = by_id[tid]
            t["status"] = "queued"
            t["attempt"] = 0
            t["error"] = None
            t["progress_pct"] = 0.0
            t["input_versions"] = {**t["input_versions"], "regen_nonce": bump_tag}
            t["timestamps"]["updated_at"] = utc_now()
            self.store.save_task(t, max_retries=t["max_retries"])

        self._paused_projects.discard(project_id)
        self._stopped_projects.discard(project_id)
        self.store.update_project(project_id, status="running")
        if self.auto_start_worker:
            self.start_worker()
        self.bus.publish(
            "production.regenerated_selective",
            {"start_task_id": start_task_id, "affected": sorted(affected), "unaffected_preserved": unaffected, "reason": reason},
            project_id=project_id,
        )
        return {"affected_tasks": sorted(affected), "unaffected_preserved_tasks": unaffected}

    def export_package(self, project_id: str) -> dict[str, Any]:
        proj = self.store.get_project(project_id)
        if not proj:
            raise KeyError(f"Project not found: {project_id}")
        run_dir = Path(proj["metadata"]["run_dir"])
        export_dir = run_dir / "export_bundle"
        export_dir.mkdir(parents=True, exist_ok=True)
        shared = self.store.get_shared_memory(project_id)
        manifest = {
            "project_id": project_id,
            "title": proj["title"],
            "stage_mode": proj["stage_mode"],
            "human_approval_status": proj["human_approval_status"],
            "exported_at": utc_now(),
            "tasks": self.store.list_tasks(project_id),
            "assets": self.store.list_assets(project_id),
            "quality_reports": self.store.list_quality_reports(project_id),
            "final_mp4": shared.get("final_mp4"),
            "edit_project": shared.get("edit_project"),
            "master_blend": shared.get("master_blend"),
        }
        mpath = export_dir / "export_manifest.json"
        mpath.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
        self.bus.publish("production.exported", {"manifest_path": str(mpath)}, project_id=project_id)
        return {"manifest_path": str(mpath), "sha256": sha256_file(mpath), "final_mp4": shared.get("final_mp4")}

    # --- Corrupted Frame Injection, Detection, Ticket, Repair & Re-Inspection (Acceptance #4) ---
    def run_corrupted_frame_repair_drill(self, source_frames_dir: Path, test_out_dir: Path, target_frame_idx: int = 10) -> dict[str, Any]:
        """
        Isolated copy drill (NEVER modifies production frames):
        1. Copies a small slice of real frames into an isolated test copy.
        2. Injects a corrupted/black frame at target_frame_idx.
        3. Runs automated QC detection -> verifies defect caught + opens repair ticket.
        4. Repairs the corrupted frame from verified backup/re-render source.
        5. Re-inspects and closes repair ticket while keeping automated vs human review strictly separated.
        """
        test_out_dir.mkdir(parents=True, exist_ok=True)
        work_frames = test_out_dir / "frames_copy"
        if work_frames.exists():
            shutil.rmtree(work_frames)
        work_frames.mkdir(parents=True, exist_ok=True)

        src_pngs = sorted(source_frames_dir.glob("frame_*.png"))[:24]
        if len(src_pngs) < 12:
            raise FileNotFoundError(f"Need at least 12 real PNG frames in {source_frames_dir} for drill")

        for p in src_pngs:
            shutil.copy2(p, work_frames / p.name)

        target_name = src_pngs[min(target_frame_idx, len(src_pngs) - 1)].name
        corrupt_path = work_frames / target_name
        orig_sha = sha256_file(corrupt_path)

        # Inject a severely corrupted (all-black + broken payload) frame
        img = cv2.imread(str(corrupt_path))
        h, w = img.shape[:2]
        black = np.zeros((h, w, 3), dtype=np.uint8)
        cv2.imwrite(str(corrupt_path), black)

        def scan_dir(d: Path) -> list[int]:
            bad: list[int] = []
            for idx, fp in enumerate(sorted(d.glob("frame_*.png"))):
                im = cv2.imread(str(fp))
                if im is None or float(np.mean(im)) < 2.5:
                    bad.append(idx)
            return bad

        detected_before = scan_dir(work_frames)
        ticket_id = f"tkt-corrupt-{uuid.uuid4().hex[:8]}"
        ticket = {
            "ticket_id": ticket_id,
            "project_id": "QC_CORRUPT_DRILL",
            "shot_id": "S01",
            "task_id": "drill_corrupt_frame",
            "defect_type": "injected_corrupt_black_frame",
            "frame_numbers": detected_before,
            "status": "open",
            "resolution": None,
            "created_at": utc_now(),
        }
        self.store.save_repair_ticket(ticket)

        # Repair by restoring clean rendered frame from canonical source sequence
        shutil.copy2(source_frames_dir / target_name, corrupt_path)
        repaired_sha = sha256_file(corrupt_path)
        detected_after = scan_dir(work_frames)

        ticket["status"] = "resolved_automated_recheck_passed" if not detected_after else "open"
        ticket["resolution"] = {
            "repaired_file": str(corrupt_path),
            "original_sha256": orig_sha,
            "repaired_sha256": repaired_sha,
            "detected_after_repair": detected_after,
            "automated_recheck_passed": len(detected_after) == 0,
            "human_review_status": "PENDING_OWNER_REVIEW",
        }
        self.store.save_repair_ticket(ticket)

        drill_report = {
            "isolated_test_dir": str(test_out_dir),
            "injected_frame_file": target_name,
            "detected_before_repair": detected_before,
            "repair_ticket_id": ticket_id,
            "detected_after_repair": detected_after,
            "repaired_matches_original_sha256": orig_sha == repaired_sha,
            "automated_status": "PASS" if (len(detected_before) >= 1 and len(detected_after) == 0) else "FAIL",
            "human_review_status": "PENDING_OWNER_REVIEW",
            "distinction_note": "Automated defect detection and repair verified; human visual approval remains distinct.",
        }
        (test_out_dir / "corrupt_frame_drill_report.json").write_text(json.dumps(drill_report, indent=2), encoding="utf-8")
        return drill_report

    # --- Synchronous single-step or full-run helper (great for tests & showcase) ---
    def step_once(self) -> bool:
        """Pick one eligible queued task whose dependencies are satisfied, validate contracts, and run it."""
        all_tasks = self.store.list_tasks()
        by_id = {t["task_id"]: t for t in all_tasks}

        candidate: dict[str, Any] | None = None
        for t in all_tasks:
            if t["status"] != "queued":
                continue
            if t["project_id"] in self._paused_projects or t["project_id"] in self._stopped_projects:
                continue
            if all(by_id.get(d, {}).get("status") in {"completed", "approved"} for d in t["dependencies"]):
                candidate = t
                break

        if not candidate:
            self._refresh_project_statuses()
            return False

        tid = candidate["task_id"]
        pid = candidate["project_id"]
        aid = candidate["agent_id"]
        adef = AGENT_MAP[aid]

        # Resource gate check (defers safely under low budget without crashing!)
        ok_res, res_reason, snap = self.resources.can_schedule(adef["resource_class"])
        if not ok_res:
            candidate["status"] = "deferred"
            candidate["error"] = {"code": "RESOURCE_DEFERRED", "message": res_reason, "retryable": True, "at": utc_now()}
            candidate["timestamps"]["updated_at"] = utc_now()
            self.store.save_task(candidate, max_retries=candidate["max_retries"])
            self.bus.publish("task.deferred_low_resources", {"reason": res_reason, "snapshot": snap}, project_id=pid, task_id=tid, agent_id=aid)
            return True

        # Idempotency deduplication: skip re-running if identical inputs+settings already completed!
        if not candidate["settings"].get("disable_dedup"):
            prior = self.store.find_completed_by_signature(
                pid, candidate["shot_id"], aid, candidate["input_versions"], candidate["settings"]
            )
            if prior and prior["task_id"] != tid:
                candidate["status"] = "completed"
                candidate["outputs"] = prior["outputs"]
                candidate["checksums"] = prior["checksums"]
                candidate["evidence"] = prior["evidence"]
                candidate["progress_pct"] = 100.0
                candidate["checkpoint"] = {"reused_from_task_id": prior["task_id"], "dedup_hit": True}
                candidate["timestamps"]["completed_at"] = utc_now()
                candidate["timestamps"]["updated_at"] = utc_now()
                validate_task_contract(candidate)
                self.store.save_task(candidate, max_retries=candidate["max_retries"])
                self.bus.publish("task.dedup_reused", {"reused_from": prior["task_id"]}, project_id=pid, task_id=tid, agent_id=aid)
                self._refresh_project_statuses()
                return True

        # Validate contract on DISPATCH
        validate_task_contract(candidate)
        candidate["status"] = "running"
        candidate["timestamps"]["started_at"] = candidate["timestamps"].get("started_at") or utc_now()
        candidate["timestamps"]["updated_at"] = utc_now()
        candidate["progress_pct"] = 15.0
        self.store.save_task(candidate, max_retries=candidate["max_retries"])
        self.bus.publish("task.started", {"attempt": candidate["attempt"]}, project_id=pid, task_id=tid, agent_id=aid)

        proj = self.store.get_project(pid)
        run_dir = Path(proj["metadata"]["run_dir"]) if proj else (self.outputs_dir / pid)
        t0 = time.perf_counter()
        try:
            res = execute_agent_task(candidate, self.store, self.resources, self.router, run_dir)
            candidate["outputs"] = res["outputs"]
            candidate["checksums"] = res["checksums"]
            candidate["evidence"] = res["evidence"]
            candidate["tool_used"] = res.get("tool_used")
            candidate["model_used"] = res.get("model_used")
            candidate["duration_sec"] = round(time.perf_counter() - t0, 3)
            candidate["progress_pct"] = 100.0
            candidate["status"] = "completed"
            candidate["error"] = None
            candidate["checkpoint"] = {"completed_stage": True, "saved_at": utc_now()}
            candidate["timestamps"]["completed_at"] = utc_now()
            candidate["timestamps"]["updated_at"] = utc_now()

            # Strict JSON Schema validation ON RECEIPT
            validate_task_contract(candidate)
            self.store.save_task(candidate, max_retries=candidate["max_retries"])
            self.bus.publish(
                "task.completed",
                {"duration_sec": candidate["duration_sec"], "tool_used": candidate["tool_used"]},
                project_id=pid,
                task_id=tid,
                agent_id=aid,
            )
        except Exception as exc:
            candidate["duration_sec"] = round(time.perf_counter() - t0, 3)
            candidate["attempt"] = int(candidate["attempt"]) + 1
            max_retries = int(candidate.get("max_retries", 2))
            retryable = candidate["attempt"] <= max_retries and not isinstance(exc, (SchemaValidationError, FileNotFoundError))
            candidate["error"] = {
                "code": type(exc).__name__,
                "message": str(exc),
                "retryable": retryable,
                "at": utc_now(),
            }
            candidate["timestamps"]["updated_at"] = utc_now()
            if retryable:
                candidate["status"] = "queued"
                self.bus.publish(
                    "task.auto_retry_scheduled",
                    {"attempt": candidate["attempt"], "max_retries": max_retries, "error": str(exc)},
                    project_id=pid,
                    task_id=tid,
                    agent_id=aid,
                )
            else:
                # Bounded auto-retry exhausted or fatal missing asset -> escalate to human review!
                candidate["status"] = "needs_review"
                self.evolution.record_error_solution(
                    category=aid,
                    error_signature=f"{type(exc).__name__}@{aid}",
                    root_cause=str(exc),
                    solution="Escalated to human review after bounded retry policy (max 2 auto-retries).",
                )
                self.bus.publish(
                    "task.escalated_needs_review",
                    {"attempt": candidate["attempt"], "error": str(exc)},
                    project_id=pid,
                    task_id=tid,
                    agent_id=aid,
                )
            self.store.save_task(candidate, max_retries=max_retries)

        self._refresh_project_statuses()
        return True

    def _refresh_project_statuses(self) -> None:
        for p in self.store.list_projects():
            pid = p["project_id"]
            if p["status"] in {"approved", "rejected", "stopped", "paused"}:
                continue
            tasks = self.store.list_tasks(pid)
            if not tasks:
                continue
            statuses = {t["status"] for t in tasks}
            if statuses <= {"completed", "approved"}:
                self.store.update_project(pid, status="ready_for_review")
                self.bus.publish("production.ready_for_review", {"note": "Automated pipeline complete; awaiting owner approval"}, project_id=pid)
            elif "needs_review" in statuses or "failed" in statuses:
                if "running" not in statuses and "queued" not in statuses:
                    self.store.update_project(pid, status="needs_review")
            elif "deferred" in statuses and "running" not in statuses and "queued" not in statuses:
                self.store.update_project(pid, status="deferred")

    def _worker_loop(self) -> None:
        while not self._stop_flag:
            did_work = self.step_once()
            if not did_work:
                time.sleep(0.35)

    def get_agent_telemetry(self) -> list[dict[str, Any]]:
        """Compute real live status, active task, progress, tool, model, outputs, errors & QC for every agent."""
        all_tasks = self.store.list_tasks()
        all_qc = self.store.list_quality_reports()
        res_snap = self.resources.snapshot()
        result: list[dict[str, Any]] = []
        for adef in AGENT_DEFINITIONS:
            aid = adef["agent_id"]
            my_tasks = [t for t in all_tasks if t["agent_id"] == aid]
            latest = my_tasks[-1] if my_tasks else None
            completed_cnt = sum(1 for t in my_tasks if t["status"] in {"completed", "approved"})
            failed_cnt = sum(1 for t in my_tasks if t["status"] in {"failed", "needs_review"})
            running = next((t for t in my_tasks if t["status"] == "running"), None)
            if running:
                status = "running"
                current_task = running["task_id"]
                progress = running["progress_pct"]
            elif latest:
                status = latest["status"]
                current_task = latest["task_id"]
                progress = latest["progress_pct"]
            else:
                status = "idle"
                current_task = None
                progress = 0.0
            result.append(
                {
                    **adef,
                    "live_status": status,
                    "current_task_id": current_task,
                    "progress_pct": round(progress, 1),
                    "model_active": latest.get("model_used") if latest else (adef["preferred_model_capabilities"][0] if adef["preferred_model_capabilities"] else "deterministic"),
                    "tool_last_used": latest.get("tool_used") if latest else None,
                    "completed_tasks": completed_cnt,
                    "failed_or_review_tasks": failed_cnt,
                    "last_duration_sec": latest.get("duration_sec", 0.0) if latest else 0.0,
                    "last_outputs": latest.get("outputs", {}) if latest else {},
                    "last_error": latest.get("error") if latest else None,
                    "recent_tasks": my_tasks[-5:],
                    "quality_summary": [q for q in all_qc if aid == "ai-quality-inspector"][:6],
                    "host_ram_load_pct": res_snap["ram_load_pct"],
                    "host_vram_used_mb": res_snap["gpu"].get("vram_used_mb"),
                }
            )
        return result
