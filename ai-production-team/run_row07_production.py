"""End-to-end runner for ROW-07 — THE ARRIVAL via ROW AI Production Orchestrator."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from orchestrator.acceptance import initialize_acceptance_ledger
from orchestrator.agents import AGENT_DEFINITIONS
from orchestrator.config import WORKTREE_ROOT
from orchestrator.engine import DEFAULT_10_STAGE_DAG, ProductionOrchestrator
from orchestrator.resources import RESOURCE_PROFILES
from orchestrator.storage import utc_now


def write_registries(orch: ProductionOrchestrator, project_id: str) -> None:
    shared = orch.store.get_shared_memory(project_id)
    tasks = orch.store.list_tasks(project_id)

    (WORKTREE_ROOT / "AI-TEAM-REGISTRY.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "generated_at": utc_now(),
                "team_size": len(AGENT_DEFINITIONS),
                "agents": orch.get_agent_telemetry(),
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    (WORKTREE_ROOT / "MODEL-REGISTRY.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "generated_at": utc_now(),
                "local_first_policy": True,
                "models": orch.router.list_models(),
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    eng_probes = shared.get("engine_probes", {})
    (WORKTREE_ROOT / "ENGINE-REGISTRY.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "generated_at": utc_now(),
                "allowed_statuses": ["FUNCTIONAL", "PARTIAL", "INSTALLED UNTESTED", "NOT INSTALLED", "BLOCKED", "UNSUPPORTED"],
                **eng_probes,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    (WORKTREE_ROOT / "RESOURCE-PROFILES.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "generated_at": utc_now(),
                "active_mode": orch.resources.active_mode,
                "host_snapshot": orch.resources.snapshot(),
                "profiles": RESOURCE_PROFILES,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    (WORKTREE_ROOT / "PRODUCTION-WORKFLOW.json").write_text(
        json.dumps(
            {
                "workflow_id": "row07-the-arrival-v1",
                "version": "1.0.0",
                "project_id": project_id,
                "title": "ROW-07 — THE ARRIVAL",
                "stage_mode": "final_review",
                "target_spec": {
                    "width": 1920,
                    "height": 1080,
                    "fps": 24,
                    "duration_seconds": 30.0,
                    "total_frames": 720,
                    "codec": "H.264/AAC MP4",
                },
                "stages": [
                    {
                        "task_id": t["task_id"],
                        "shot_id": t["shot_id"],
                        "agent_id": t["agent_id"],
                        "dependencies": t["dependencies"],
                        "status": t["status"],
                        "duration_sec": t["duration_sec"],
                    }
                    for t in tasks
                ],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    (WORKTREE_ROOT / "QUALITY-RULES.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "generated_at": utc_now(),
                "automated_vs_human_separation": True,
                "auto_retry_limit": 2,
                "rules": [
                    {"rule_id": "QC-01", "name": "Full FFmpeg Decode Integrity", "threshold": "0 decode errors", "automated": True},
                    {"rule_id": "QC-02", "name": "Exact Target Resolution & Frame Count", "threshold": "1920x1080 @ 24fps, 720 frames, 30.0s", "automated": True},
                    {"rule_id": "QC-03", "name": "Black / Corrupt Frame Detection", "threshold": "mean_luma >= 3.0 outside intentional fade windows", "automated": True},
                    {"rule_id": "QC-04", "name": "Intra-shot Flicker Guard", "threshold": "abs(delta_luma) <= 45.0 between non-cut consecutive frames", "automated": True},
                    {"rule_id": "QC-05", "name": "Optical Flow Motion Continuity", "threshold": "Farneback dense flow tracked per shot", "automated": True},
                    {"rule_id": "QC-06", "name": "Foot Ground Contact & Slide Measurement", "threshold": "Ground penetration == 0.0m, stance slide measured & logged honestly", "automated": True},
                    {"rule_id": "QC-07", "name": "Canonical Identity & Creative Sign-off", "threshold": "Explicit owner review required; never auto-approved", "automated": False},
                ],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-id", default="ROW07_THE_ARRIVAL_V1")
    parser.add_argument("--stage-mode", default="final_review", choices=["preview", "final_review"])
    parser.add_argument("--samples", type=int, default=6)
    args = parser.parse_args()

    orch = ProductionOrchestrator()
    initialize_acceptance_ledger(orch.store)
    orch.resources.set_mode("BALANCED")

    existing = orch.store.get_project(args.project_id)
    if existing:
        print(f"Resuming existing project {args.project_id}...")
        orch.resume_production(args.project_id)
    else:
        print(f"Creating production {args.project_id} ({args.stage_mode})...")
        orch.create_production(
            title="ROW-07 — THE ARRIVAL",
            brief="30-second 1920x1080 24fps (720 frames) futuristic sunset city film starring canonical ROW-07 with 6 cinematic shots and official ROW GEN STUDIO logo.",
            stage_mode=args.stage_mode,
            project_id=args.project_id,
            settings={"samples": args.samples},
        )
        orch.start_production(args.project_id)

    # Stop background worker thread and drive synchronously so we print live stage progress cleanly
    orch.stop_worker(timeout=3.0)
    t_all = time.perf_counter()
    while True:
        did = orch.step_once()
        tasks = orch.store.list_tasks(args.project_id)
        for t in tasks:
            if t["status"] in {"completed", "needs_review", "failed"}:
                pass
        done_cnt = sum(1 for t in tasks if t["status"] in {"completed", "approved"})
        rev_cnt = sum(1 for t in tasks if t["status"] in {"needs_review", "failed"})
        print(f"[PROGRESS] {done_cnt}/{len(tasks)} completed, {rev_cnt} needs_review/failed", flush=True)
        if not did or (done_cnt + rev_cnt) >= len(tasks):
            break

    total_sec = round(time.perf_counter() - t_all, 2)
    # Record fixed-scene EEVEE vs Cycles benchmark into Evolution Engine
    shared = orch.store.get_shared_memory(args.project_id)
    bench_file = Path(orch.outputs_dir / args.project_id / "10_pipeline" / "blender_benchmark_results.json")
    if bench_file.is_file():
        bdata = json.loads(bench_file.read_text(encoding="utf-8"))
        orch.evolution.record_benchmark(
            scene_id="ROW07_THE_ARRIVAL_F0180",
            engine_a="BLENDER_EEVEE_NEXT",
            engine_b="CYCLES_CUDA_OPTIX",
            before_metrics=bdata.get("eevee_next", {}),
            after_metrics={"cycles_cpu": bdata.get("cycles_cpu"), "cycles_cuda": bdata.get("cycles_cuda"), "cycles_optix": bdata.get("cycles_optix")},
            recommendation="Use EEVEE Next for fast 720-frame 1080p production review under 6GB VRAM; reserve Cycles OptiX/CUDA for hero stills and look-dev.",
        )

    export_info = orch.export_package(args.project_id)
    write_registries(orch, args.project_id)

    summary = {
        "project_id": args.project_id,
        "total_elapsed_sec": total_sec,
        "peak_resources": orch.resources.snapshot()["peak_stats"],
        "tasks": [{k: t[k] for k in ("task_id", "agent_id", "status", "duration_sec", "error")} for t in orch.store.list_tasks(args.project_id)],
        "export": export_info,
        "final_mp4": shared.get("final_mp4"),
        "master_qc": shared.get("master_qc", {}).get("ffprobe"),
    }
    print("PRODUCTION_SUMMARY_JSON:" + json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
