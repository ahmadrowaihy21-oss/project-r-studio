"""ROW Production Evolution Engine: error/solution memory, fixed-scene benchmarks, skills library, and reversible proposals."""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from .config import SPORTIX_SKILLS_ROOT
from .storage import OrchestratorStore, utc_now


class EvolutionEngine:
    """
    Tracks operational experience via structured retrieval and A/B benchmarks.
    Explicitly distinguishes deterministic solution retrieval from actual ML model fine-tuning/retraining.
    """

    LEARNING_MODE_NOTE = (
        "Solution Retrieval & Verified Parameter Optimization (NOT neural model weight retraining)."
    )

    def __init__(self, store: OrchestratorStore) -> None:
        self.store = store
        self._seed_initial_knowledge()

    def _seed_initial_knowledge(self) -> None:
        existing = self.store.list_evolution_records()
        if existing:
            return
        self.record_error_solution(
            category="encoder",
            error_signature="ffmpeg9.1_h264_nvenc_api_mismatch",
            root_cause="FFmpeg 9.1 requires NVENC API 13.1 (driver 610+), host GTX 1660 SUPER has driver 555.99 (API 12.2).",
            solution="Use libx264 (CRF 18, yuv420p) on CPU for guaranteed decode integrity or FFmpeg 6.1.1 portable for NVENC.",
            before_metrics={"status": "FAIL", "codec": "h264_nvenc@ffmpeg9.1"},
            after_metrics={"status": "PASS", "codec": "libx264@ffmpeg9.1", "decode_errors": 0},
            reversible=True,
        )
        self.record_error_solution(
            category="character_framing",
            error_signature="row07_yaw_180_calibration",
            root_cause="Canonical ABO7MEED-07.blend faces -Y in Blender space; placing cameras on +Y shows back of character.",
            solution="Orient cameras along -Y front hemisphere or rotate rig cleanly while preserving foot-ground contact at Z=0.",
            before_metrics={"facing": "back_to_camera"},
            after_metrics={"facing": "front_3quarter_verified"},
            reversible=True,
        )

    def record_error_solution(
        self,
        category: str,
        error_signature: str,
        root_cause: str,
        solution: str,
        before_metrics: dict[str, Any] | None = None,
        after_metrics: dict[str, Any] | None = None,
        reversible: bool = True,
    ) -> dict[str, Any]:
        rid = f"sol-{uuid.uuid4().hex[:10]}"
        return self.store.save_evolution_record(
            record_id=rid,
            record_type="error_solution",
            category=category,
            summary=f"{error_signature}: {solution}",
            data={
                "error_signature": error_signature,
                "root_cause": root_cause,
                "solution": solution,
                "before_metrics": before_metrics or {},
                "after_metrics": after_metrics or {},
                "reversible": reversible,
                "learning_mechanism": self.LEARNING_MODE_NOTE,
                "is_model_retraining": False,
            },
            status="verified",
        )

    def record_rejection(self, project_id: str, shot_id: str, reason: str, reviewer: str = "owner") -> dict[str, Any]:
        rid = f"rej-{uuid.uuid4().hex[:10]}"
        return self.store.save_evolution_record(
            record_id=rid,
            record_type="rejection",
            category="quality_feedback",
            summary=f"Rejected {project_id}/{shot_id}: {reason}",
            data={
                "project_id": project_id,
                "shot_id": shot_id,
                "reason": reason,
                "reviewer": reviewer,
                "learning_mechanism": self.LEARNING_MODE_NOTE,
                "is_model_retraining": False,
            },
            status="logged",
        )

    def record_benchmark(
        self,
        scene_id: str,
        engine_a: str,
        engine_b: str,
        before_metrics: dict[str, Any],
        after_metrics: dict[str, Any],
        recommendation: str,
    ) -> dict[str, Any]:
        rid = f"bench-{uuid.uuid4().hex[:10]}"
        return self.store.save_evolution_record(
            record_id=rid,
            record_type="benchmark",
            category="render_comparison",
            summary=f"{scene_id}: {engine_a} vs {engine_b}",
            data={
                "scene_id": scene_id,
                "engine_a": engine_a,
                "engine_b": engine_b,
                "before_metrics": before_metrics,
                "after_metrics": after_metrics,
                "recommendation": recommendation,
                "learning_mechanism": self.LEARNING_MODE_NOTE,
                "is_model_retraining": False,
            },
            status="measured",
        )

    def propose_improvement(
        self,
        title: str,
        target_component: str,
        proposed_change: dict[str, Any],
        rollback_plan: str,
        validation_test: str,
    ) -> dict[str, Any]:
        rid = f"prop-{uuid.uuid4().hex[:10]}"
        return self.store.save_evolution_record(
            record_id=rid,
            record_type="proposal",
            category=target_component,
            summary=title,
            data={
                "target_component": target_component,
                "proposed_change": proposed_change,
                "rollback_plan": rollback_plan,
                "validation_test": validation_test,
                "requires_test_and_human_review": True,
                "applied_to_production": False,
                "learning_mechanism": self.LEARNING_MODE_NOTE,
                "is_model_retraining": False,
                "proposed_at": utc_now(),
            },
            status="pending_review",
        )

    def retrieve_solutions(self, query: str) -> list[dict[str, Any]]:
        q = query.lower().strip()
        records = self.store.list_evolution_records("error_solution")
        if not q:
            return records
        return [
            r
            for r in records
            if q in r["summary"].lower()
            or q in r["category"].lower()
            or q in str(r["data"].get("root_cause", "")).lower()
        ]

    def list_skills_library(self) -> list[dict[str, Any]]:
        skills: list[dict[str, Any]] = []
        if SPORTIX_SKILLS_ROOT.is_dir():
            for d in sorted(SPORTIX_SKILLS_ROOT.iterdir()):
                skill_md = d / "SKILL.md"
                if d.is_dir() and skill_md.is_file():
                    first_lines = skill_md.read_text(encoding="utf-8", errors="ignore").splitlines()[:8]
                    desc = next((ln.split(":", 1)[1].strip() for ln in first_lines if ln.startswith("description:")), "")
                    skills.append(
                        {
                            "skill_id": d.name,
                            "source": "installed_local_skill",
                            "path": str(skill_md),
                            "description": desc,
                            "verified": True,
                        }
                    )
        # Add built-in inspected local skill engines
        skills.extend(
            [
                {
                    "skill_id": "row-liquid-morph-engine",
                    "source": "local_sibling_repo",
                    "path": r"C:\Users\ahmad\OneDrive\Documents\ChatGPT\PROJECT R STUDIO\row-liquid-morph-engine",
                    "description": "Local Three.js/SDF/particle morph lab (independent repo; original external skill unavailable, custom src implemented).",
                    "verified": True,
                },
                {
                    "skill_id": "rowaihy-visual-realism-engine",
                    "source": "local_sibling_venv",
                    "path": r"C:\Users\ahmad\OneDrive\Documents\ChatGPT\PROJECT R STUDIO\rowaihy-visual-realism-engine",
                    "description": "Python venv shell referencing ROW_MOTION_STUDIO packages; no standalone shader/realism source modules present yet.",
                    "verified": True,
                },
            ]
        )
        return skills
