"""Pre-execution Acceptance Ledger with fixed IDs for ROW GEN STUDIO | AI Production Team V1.0."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .storage import OrchestratorStore, utc_now


FIXED_ACCEPTANCE_ITEMS: list[tuple[str, str, str]] = [
    # 10 Agents
    ("ACC-AGT-01", "agents", "AI Director: 6-shot numbered storyboard, shotlist, dependencies & assignments"),
    ("ACC-AGT-02", "agents", "AI Character Artist: canonical ROW-07 workcopy, 4-view reference sheet & mesh integrity report"),
    ("ACC-AGT-03", "agents", "AI Animation Engineer: playable 720-frame walk+expression rig, foot-slide & limb/eye metrics"),
    ("ACC-AGT-04", "agents", "AI Environment Artist: reopenable sunset futuristic city .blend, asset list & memory estimate"),
    ("ACC-AGT-05", "agents", "AI Cinematographer: 6 saved camera paths (Crane/Dolly/Track/Handheld/Orbit/Finale) & previews"),
    ("ACC-AGT-06", "agents", "AI VFX Artist: Shot 05 luminous particles/rings layer with BEFORE vs AFTER comparison"),
    ("ACC-AGT-07", "agents", "AI Render Manager: preview + 1920x1080 render + interrupted-job resume proof without duplicate frames"),
    ("ACC-AGT-08", "agents", "AI Video Editor: editable timeline, licensed audio provenance, official logo end card, 16:9/9:16/1:1 MP4"),
    ("ACC-AGT-09", "agents", "AI Quality Inspector: FFprobe + full FFmpeg decode + per-shot QC reports + contact sheet + repair drill"),
    ("ACC-AGT-10", "agents", "AI Pipeline Engineer: multi-engine probe + Blender<->OpenUSD animated roundtrip comparison"),
    # Key Integrations (Section 4)
    ("ACC-INT-01", "integrations", "Blender 4.5 LTS (EEVEE Next + Cycles + Geometry Nodes + OpenEXR + Alembic + FBX + GLB)"),
    ("ACC-INT-02", "integrations", "OpenUSD (pxr 26.11) animated stage validation & Blender roundtrip"),
    ("ACC-INT-03", "integrations", "FFmpeg 9.1 & FFprobe 9.1 encode, full-file decode & metadata inspection"),
    ("ACC-INT-04", "integrations", "OpenCV 5.1 automated QC (black/corrupt frame, flicker, Farneback optical flow)"),
    ("ACC-INT-05", "integrations", "PyTorch 2.9.1+cu126 & NVIDIA CUDA + ComfyUI 0.49.0 / SD1.5 local discovery"),
    ("ACC-INT-06", "integrations", "Unreal Engine 5.9 + Twinmotion + RealityScan + Ollama honest status classification"),
    ("ACC-INT-07", "integrations", "Sibling labs live API health: ROW MOTION (8808) & ROW Render Lab (8810) + shared GPU lock"),
    # 11 Control Room Actions (Section 6)
    ("ACC-CTL-01", "controls", "Create Production action creates validated project & 10-stage DAG"),
    ("ACC-CTL-02", "controls", "Start action transitions queued tasks to active execution"),
    ("ACC-CTL-03", "controls", "Pause action halts queued dispatch cleanly"),
    ("ACC-CTL-04", "controls", "Resume action restores queued execution from checkpoint"),
    ("ACC-CTL-05", "controls", "Stop action stops pending/queued tasks without affecting sibling labs"),
    ("ACC-CTL-06", "controls", "Retry action resets failed/stopped task and re-executes"),
    ("ACC-CTL-07", "controls", "Review action returns full QC reports, tickets, assets & human approval gate"),
    ("ACC-CTL-08", "controls", "Approve action records explicit owner approval"),
    ("ACC-CTL-09", "controls", "Reject action records reason and logs to Evolution Engine"),
    ("ACC-CTL-10", "controls", "Regenerate action invalidates ONLY target stage & downstream dependents"),
    ("ACC-CTL-11", "controls", "Export action emits verified export manifest with SHA256"),
    # 6 Core Acceptance Tests (Section 8)
    ("ACC-TST-01", "acceptance_tests", "Test 1: Full end-to-end Director-to-Export run with versioned assets & task lineage"),
    ("ACC-TST-02", "acceptance_tests", "Test 2: Invalid schema rejection, missing asset escalation, worker kill/restart recovery & dedup"),
    ("ACC-TST-03", "acceptance_tests", "Test 3: Low-resource test budget safely defers tasks without harming host/Codex"),
    ("ACC-TST-04", "acceptance_tests", "Test 4: Corrupted frame injection -> detection -> ticket -> repair -> automated re-inspection"),
    ("ACC-TST-05", "acceptance_tests", "Test 5: Baseline PROJECT R STUDIO tests (npm test & build) pass with zero regression"),
    ("ACC-TST-06", "acceptance_tests", "Test 6: Live Control Room UI (AR RTL/EN, 22 pages, persistence) + ROW-07 30s 1080p 24fps 720-frame film + reopenable sources"),
]


def initialize_acceptance_ledger(store: OrchestratorStore) -> list[dict[str, Any]]:
    for item_id, cat, title in FIXED_ACCEPTANCE_ITEMS:
        store.upsert_acceptance_item(item_id, cat, title, "NOT_TESTED", "Planned pre-execution ledger item", [])
    return store.list_acceptance_items()


def export_test_results_json(store: OrchestratorStore, out_path: Path, film_metrics: dict[str, Any], integration_summary: dict[str, Any]) -> dict[str, Any]:
    items = store.list_acceptance_items()
    total = len(items)
    passed = sum(1 for x in items if x["status"] == "PASSED")
    failed = sum(1 for x in items if x["status"] == "FAILED")
    blocked = sum(1 for x in items if x["status"] == "BLOCKED")
    not_tested = sum(1 for x in items if x["status"] == "NOT_TESTED")

    film_items = [x for x in items if x["item_id"].startswith("ACC-AGT-") or x["item_id"] in {"ACC-TST-01", "ACC-TST-04", "ACC-TST-06"}]
    film_passed = sum(1 for x in film_items if x["status"] == "PASSED")

    int_items = [x for x in items if x["item_id"].startswith("ACC-INT-")]
    int_passed = sum(1 for x in int_items if x["status"] == "PASSED")

    payload = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "overall_acceptance": {
            "passed": passed,
            "total": total,
            "ratio_text": f"{passed}/{total}",
            "percentage": round((passed / total) * 100.0, 2) if total else 0.0,
            "failed": failed,
            "blocked": blocked,
            "not_tested": not_tested,
        },
        "separated_metrics": {
            "film_production_readiness": {
                "passed": film_passed,
                "total": len(film_items),
                "ratio_text": f"{film_passed}/{len(film_items)}",
                "percentage": round((film_passed / len(film_items)) * 100.0, 2) if film_items else 0.0,
                "human_creative_approval": "PENDING_OWNER_REVIEW",
                "film_metrics": film_metrics,
            },
            "integration_coverage": {
                "acceptance_passed": int_passed,
                "acceptance_total": len(int_items),
                "engine_probe_by_status": integration_summary.get("by_status", {}),
                "engine_probe_total": integration_summary.get("total", 0),
            },
        },
        "items": items,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload
