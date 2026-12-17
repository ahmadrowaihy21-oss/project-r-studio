"""
Comprehensive acceptance, chaos, schema, resource-throttling, corrupted-frame repair,
and live HTTP Control Room API test suite for ROW GEN STUDIO | AI Production Team V1.0.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PKG_ROOT = Path(__file__).resolve().parents[1]
WORKTREE_ROOT = PKG_ROOT.parent
sys.path.insert(0, str(PKG_ROOT))

from orchestrator.agents import AGENT_DEFINITIONS
from orchestrator.engine import ProductionOrchestrator
from orchestrator.schema_validator import SchemaValidationError, validate_task_contract
from orchestrator.server import create_app


@pytest.fixture()
def isolated_orch(tmp_path: Path) -> ProductionOrchestrator:
    db = tmp_path / "test_orch.sqlite"
    out = tmp_path / "outputs"
    orch = ProductionOrchestrator(db_path=db, outputs_dir=out, auto_start_worker=False)
    yield orch
    orch.stop_worker(timeout=3.0)


def test_agent_registry_has_all_10_agents():
    assert len(AGENT_DEFINITIONS) == 10
    ids = {a["agent_id"] for a in AGENT_DEFINITIONS}
    expected = {
        "ai-director",
        "ai-character-artist",
        "ai-animation-engineer",
        "ai-environment-artist",
        "ai-cinematographer",
        "ai-vfx-artist",
        "ai-render-manager",
        "ai-video-editor",
        "ai-quality-inspector",
        "ai-pipeline-engineer",
    }
    assert ids == expected


def test_reject_invalid_task_contract_schema():
    invalid_task = {
        "project_id": "BAD ID WITH SPACES!",
        "shot_id": "S01",
        "task_id": "t1",
        "agent_id": "nonexistent-agent",
        "dependencies": ["dup", "dup"],
        "input_versions": {},
        "settings": {},
        "status": "unknown_status",
        "attempt": -1,
        "timestamps": {},
        "outputs": {},
        "checksums": {},
        "evidence": [],
        "error": None,
    }
    with pytest.raises(SchemaValidationError) as exc:
        validate_task_contract(invalid_task)
    assert len(exc.value.errors) >= 4


def test_missing_asset_and_bounded_auto_retry_escalation(isolated_orch: ProductionOrchestrator):
    # 1. Missing asset escalates immediately to needs_review without looping
    res = isolated_orch.create_production(
        title="Chaos Missing Asset",
        brief="Verify missing asset handling",
        stage_mode="preview",
        project_id="CHAOS_MISSING",
        custom_tasks=[
            {
                "task_id": "t_missing",
                "shot_id": "S01",
                "agent_id": "ai-director",
                "dependencies": [],
                "settings": {"simulate_missing_asset": "C:/nonexistent/missing_asset_999.blend"},
            }
        ],
    )
    isolated_orch.start_production("CHAOS_MISSING")
    isolated_orch.stop_worker(timeout=2.0)
    isolated_orch.step_once()
    t = isolated_orch.store.get_task("t_missing")
    assert t["status"] == "needs_review"
    assert t["error"]["code"] == "FileNotFoundError"

    # 2. Transient worker failure retries max 2 times then escalates on 3rd failure
    isolated_orch.create_production(
        title="Chaos Bounded Retry",
        brief="Verify max 2 auto-retries",
        stage_mode="preview",
        project_id="CHAOS_RETRY",
        custom_tasks=[
            {
                "task_id": "t_retry",
                "shot_id": "S01",
                "agent_id": "ai-director",
                "dependencies": [],
                "settings": {"simulate_transient_failures": 5},
                "max_retries": 2,
            }
        ],
    )
    isolated_orch.start_production("CHAOS_RETRY")
    isolated_orch.stop_worker(timeout=2.0)
    isolated_orch.step_once()  # attempt 1 -> queued
    assert isolated_orch.store.get_task("t_retry")["status"] == "queued"
    isolated_orch.step_once()  # attempt 2 -> queued
    assert isolated_orch.store.get_task("t_retry")["status"] == "queued"
    isolated_orch.step_once()  # attempt 3 (> max_retries 2) -> needs_review
    t_final = isolated_orch.store.get_task("t_retry")
    assert t_final["status"] == "needs_review"
    assert t_final["attempt"] == 3


def test_crash_recovery_deduplication_and_selective_invalidation(isolated_orch: ProductionOrchestrator):
    isolated_orch.create_production(
        title="Dedup & Recovery Test",
        brief="Verify restart recovery, dedup, and selective downstream invalidation",
        stage_mode="preview",
        project_id="DEDUP_PROJ",
        custom_tasks=[
            {"task_id": "t_dir_1", "shot_id": "ALL", "agent_id": "ai-director", "dependencies": []},
            {"task_id": "t_dir_dup", "shot_id": "ALL", "agent_id": "ai-director", "dependencies": ["t_dir_1"]},
        ],
    )
    isolated_orch.start_production("DEDUP_PROJ")
    isolated_orch.stop_worker(timeout=2.0)

    # Simulate crash while t_dir_1 was running
    t1 = isolated_orch.store.get_task("t_dir_1")
    t1["status"] = "running"
    isolated_orch.store.save_task(t1)
    recovered = isolated_orch.store.recover_interrupted_tasks()
    assert "t_dir_1" in recovered
    assert isolated_orch.store.get_task("t_dir_1")["status"] == "queued"

    # Run t_dir_1 -> completes; run t_dir_dup -> hits idempotency dedup!
    isolated_orch.step_once()
    assert isolated_orch.store.get_task("t_dir_1")["status"] == "completed"
    isolated_orch.step_once()
    t2 = isolated_orch.store.get_task("t_dir_dup")
    assert t2["status"] == "completed"
    assert t2["checkpoint"].get("dedup_hit") is True
    assert t2["checkpoint"].get("reused_from_task_id") == "t_dir_1"

    # Selective invalidation: regenerating t_dir_dup preserves t_dir_1 untouched!
    regen = isolated_orch.regenerate_from_task("DEDUP_PROJ", "t_dir_dup", reason="asset_change")
    isolated_orch.stop_worker(timeout=2.0)
    assert regen["affected_tasks"] == ["t_dir_dup"]
    assert regen["unaffected_preserved_tasks"] == ["t_dir_1"]
    assert isolated_orch.store.get_task("t_dir_1")["status"] == "completed"
    assert isolated_orch.store.get_task("t_dir_dup")["status"] == "queued"


def test_low_resource_budget_defers_safely(isolated_orch: ProductionOrchestrator):
    isolated_orch.create_production(
        title="Low Resource Pressure Test",
        brief="Safe deferral under tight test budget",
        stage_mode="preview",
        project_id="RES_PRESSURE",
        custom_tasks=[
            {"task_id": "t_res_1", "shot_id": "S01", "agent_id": "ai-director", "dependencies": []}
        ],
    )
    isolated_orch.start_production("RES_PRESSURE")
    isolated_orch.stop_worker(timeout=2.0)

    # Set safe artificial test budget ceiling (max 1% RAM load -> always triggers safe deferral without hurting host!)
    isolated_orch.resources.set_test_budget_override({"max_ram_load_pct": 1})
    isolated_orch.step_once()
    t = isolated_orch.store.get_task("t_res_1")
    assert t["status"] == "deferred"
    assert t["error"]["code"] == "RESOURCE_DEFERRED"

    # Lift override, resume, and verify clean completion
    isolated_orch.resources.set_test_budget_override(None)
    isolated_orch.resume_production("RES_PRESSURE")
    isolated_orch.stop_worker(timeout=2.0)
    isolated_orch.step_once()
    assert isolated_orch.store.get_task("t_res_1")["status"] == "completed"


def test_all_11_control_room_api_actions_and_persistence(tmp_path: Path):
    db = tmp_path / "api_orch.sqlite"
    out = tmp_path / "api_out"
    app = create_app(db_path=db, outputs_dir=out)
    client = TestClient(app)

    # 1. Create Production
    r = client.post(
        "/api/productions",
        json={
            "project_id": "API_CTL_TEST",
            "title": "API Control Room Verification",
            "brief": "Test all 11 interactive actions",
            "stage_mode": "preview",
            "custom_tasks": [
                {"task_id": "api_t1", "shot_id": "S01", "agent_id": "ai-director", "dependencies": []},
            ],
        },
    )
    assert r.status_code == 200
    assert r.json()["project"]["project_id"] == "API_CTL_TEST"

    # 2. Pause / 3. Resume / 4. Stop / 5. Start / 6. Retry
    assert client.post("/api/productions/API_CTL_TEST/pause").status_code == 200
    assert client.get("/api/productions/API_CTL_TEST").json()["project"]["status"] == "paused"

    assert client.post("/api/productions/API_CTL_TEST/resume").status_code == 200
    assert client.post("/api/productions/API_CTL_TEST/stop").status_code == 200
    assert client.get("/api/productions/API_CTL_TEST").json()["project"]["status"] == "stopped"

    assert client.post("/api/productions/API_CTL_TEST/retry", json={"task_id": "api_t1"}).status_code == 200
    assert client.post("/api/productions/API_CTL_TEST/start").status_code == 200

    # Wait synchronously by stepping orchestrator
    app.state.orch.stop_worker(timeout=2.0)
    app.state.orch.step_once()
    assert client.get("/api/productions/API_CTL_TEST").json()["tasks"][0]["status"] == "completed"

    # 7. Review / 8. Reject / 9. Approve / 10. Regenerate / 11. Export
    rev = client.post("/api/productions/API_CTL_TEST/review")
    assert rev.status_code == 200
    assert rev.json()["human_approval_required"] is True

    rej = client.post("/api/productions/API_CTL_TEST/reject", json={"reason": "Test revision loop"})
    assert rej.status_code == 200
    assert rej.json()["project"]["human_approval_status"] == "REJECTED"

    ap = client.post("/api/productions/API_CTL_TEST/approve", json={"reviewer": "owner", "notes": "Verified"})
    assert ap.status_code == 200
    assert ap.json()["project"]["human_approval_status"] == "APPROVED"

    reg = client.post("/api/productions/API_CTL_TEST/regenerate", json={"task_id": "api_t1"})
    assert reg.status_code == 200
    assert "api_t1" in reg.json()["affected_tasks"]

    exp = client.post("/api/productions/API_CTL_TEST/export")
    assert exp.status_code == 200
    assert Path(exp.json()["manifest_path"]).is_file()

    # Verify persistence across a brand-new server instance reading the same SQLite DB
    app2 = create_app(db_path=db, outputs_dir=out)
    client2 = TestClient(app2)
    persisted = client2.get("/api/productions/API_CTL_TEST").json()
    assert persisted["project"]["project_id"] == "API_CTL_TEST"
    assert persisted["project"]["human_approval_status"] == "APPROVED"
    app2.state.orch.stop_worker(timeout=2.0)


def test_corrupted_frame_injection_repair_and_reinspection(isolated_orch: ProductionOrchestrator, tmp_path: Path):
    # Use actual rendered ROW-07 frames if available, else generate synthetic PNG frames
    real_frames = WORKTREE_ROOT / "ai-production-team" / "outputs" / "ROW07_THE_ARRIVAL_V1" / "07_render" / "frames_final_1920x1080"
    if not real_frames.is_dir() or len(list(real_frames.glob("frame_*.png"))) < 12:
        real_frames = tmp_path / "synth_frames"
        real_frames.mkdir()
        import cv2
        import numpy as np

        for i in range(14):
            img = np.full((180, 320, 3), 90 + i * 3, dtype=np.uint8)
            cv2.imwrite(str(real_frames / f"frame_{i:04d}.png"), img)

    drill = isolated_orch.run_corrupted_frame_repair_drill(real_frames, tmp_path / "corrupt_drill", target_frame_idx=5)
    assert drill["detected_before_repair"] == [5]
    assert drill["detected_after_repair"] == []
    assert drill["repaired_matches_original_sha256"] is True
    assert drill["automated_status"] == "PASS"
    assert drill["human_review_status"] == "PENDING_OWNER_REVIEW"
