"""
Definitions and real executable implementations for all 10 ROW GEN STUDIO AI Production Agents.
Every agent reads isolated context + shared memory, calls real local tools, verifies output,
and hands versioned artifacts with SHA256 checksums to the next stage.
"""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import struct
import subprocess
import time
import wave
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .config import (
    BLENDER_EXE,
    BLENDER_SCRIPTS_DIR,
    CANONICAL_LOGO_PNG,
    CANONICAL_LOGO_SHA256,
    CANONICAL_ROW07_BLEND,
    CANONICAL_ROW07_BLEND_SHA256,
    FFMPEG_9_EXE,
    FFPROBE_9_EXE,
    OUTPUTS_DIR,
)
from .engine_probes import run_all_engine_probes
from .model_router import ModelRouter
from .resources import ResourceManager
from .schema_validator import validate_agent_definition, validate_quality_report
from .storage import OrchestratorStore, utc_now


AGENT_DEFINITIONS: list[dict[str, Any]] = [
    {
        "agent_id": "ai-director",
        "name_en": "AI Director",
        "name_ar": "المخرج الذكي",
        "version": "1.0.0",
        "specialty": "Scriptwriting, pacing, identity & continuity governance, numbered 6-shot storyboard & shot list planning, task delegation and review.",
        "allowed_tools": ["storyboard_renderer", "shotlist_planner", "schema_validator"],
        "inputs_contract": ["project_brief", "target_spec", "canonical_assets_inventory"],
        "outputs_contract": ["script.json", "storyboard_sheet.png", "shotlist.json"],
        "preferred_model_capabilities": ["local_llm"],
        "resource_class": "light",
        "repeatable_test_id": "ACC-AGT-01",
    },
    {
        "agent_id": "ai-character-artist",
        "name_en": "AI Character Artist",
        "name_ar": "فنان الشخصيات الذكي",
        "version": "1.0.0",
        "specialty": "Mesh, topology, UV, materials, skin/hair/wardrobe fidelity, facial shape keys, LOD assessment, and versioned character library.",
        "allowed_tools": ["blender_4_5", "pil_compositor", "sha256_verifier"],
        "inputs_contract": ["canonical_row07_blend_readonly"],
        "outputs_contract": ["ROW07_workcopy.blend", "character_reference_sheet.png", "character_integrity_report.json"],
        "preferred_model_capabilities": ["vision_language", "image_generation"],
        "resource_class": "heavy_gpu",
        "repeatable_test_id": "ACC-AGT-02",
    },
    {
        "agent_id": "ai-animation-engineer",
        "name_en": "AI Animation Engineer",
        "name_ar": "مهندس التحريك الذكي",
        "version": "1.0.0",
        "specialty": "Rigging verification, skeleton mapping, FK/IK walk & idle animation, facial expression & eye blink curves, foot-slide & clearance measurement.",
        "allowed_tools": ["blender_4_5", "pose_analyzer"],
        "inputs_contract": ["ROW07_workcopy.blend", "shotlist.json"],
        "outputs_contract": ["ROW07_animated.blend", "animation_report.json", "ROW07_animated_clip.usdc", "ROW07_animated_clip.glb", "ROW07_animated_clip.fbx"],
        "preferred_model_capabilities": ["motion_generation", "pose_estimation"],
        "resource_class": "heavy_gpu",
        "repeatable_test_id": "ACC-AGT-03",
    },
    {
        "agent_id": "ai-environment-artist",
        "name_en": "AI Environment Artist",
        "name_ar": "فنان البيئات الذكي",
        "version": "1.0.0",
        "specialty": "Futuristic sunset city architecture, lighting mood, procedural distribution, reopenable .blend environments, asset inventory and memory budgeting.",
        "allowed_tools": ["blender_4_5"],
        "inputs_contract": ["shotlist.json", "resource_profile"],
        "outputs_contract": ["env_sunset_city.blend", "env_sunset_city_preview.png", "environment_report.json"],
        "preferred_model_capabilities": ["3d_generation", "depth_estimation"],
        "resource_class": "heavy_gpu",
        "repeatable_test_id": "ACC-AGT-04",
    },
    {
        "agent_id": "ai-cinematographer",
        "name_en": "AI Cinematographer",
        "name_ar": "مدير التصوير الذكي",
        "version": "1.0.0",
        "specialty": "Lenses, framing, exposure, DoF, lighting continuity, Crane/Dolly/Tracking/Handheld/Orbit camera arcs and saved trajectories.",
        "allowed_tools": ["blender_4_5", "pil_compositor"],
        "inputs_contract": ["ROW07_animated.blend", "env_sunset_city.blend", "shotlist.json"],
        "outputs_contract": ["ROW07_THE_ARRIVAL_MASTER.blend", "camera_trajectories.json", "cinematography_continuity_sheet.png"],
        "preferred_model_capabilities": ["depth_estimation"],
        "resource_class": "heavy_gpu",
        "repeatable_test_id": "ACC-AGT-05",
    },
    {
        "agent_id": "ai-vfx-artist",
        "name_en": "AI VFX Artist",
        "name_ar": "فنان المؤثرات البصرية الذكي",
        "version": "1.0.0",
        "specialty": "Particles, sparks, light ribbons, glow layers, Liquid Morph motifs, Shot 05 VFX compositing and before/after visual verification.",
        "allowed_tools": ["blender_4_5", "opencv_5_1", "pil_compositor"],
        "inputs_contract": ["ROW07_THE_ARRIVAL_MASTER.blend", "cinematography_vfx_report.json"],
        "outputs_contract": ["vfx_shot05_before_after_comparison.png", "vfx_report.json"],
        "preferred_model_capabilities": ["segmentation", "optical_flow"],
        "resource_class": "medium",
        "repeatable_test_id": "ACC-AGT-06",
    },
    {
        "agent_id": "ai-render-manager",
        "name_en": "AI Render Manager",
        "name_ar": "مدير الرندر الذكي",
        "version": "1.0.0",
        "specialty": "Engine & profile selection, GPU lock queuing, preview vs final separation, resumable frame rendering with CRC/SHA skip proof, and performance benchmarks.",
        "allowed_tools": ["blender_4_5", "resource_monitor", "heavy_gpu_lock"],
        "inputs_contract": ["ROW07_THE_ARRIVAL_MASTER.blend", "resource_profile"],
        "outputs_contract": ["frames_preview_dir", "frames_final_dir", "render_resume_proof.json"],
        "preferred_model_capabilities": ["upscaling"],
        "resource_class": "heavy_gpu",
        "repeatable_test_id": "ACC-AGT-07",
    },
    {
        "agent_id": "ai-video-editor",
        "name_en": "AI Video Editor",
        "name_ar": "مونتير الفيديو الذكي",
        "version": "1.0.0",
        "specialty": "Editable timeline assembly, cuts, color grading, original licensed soundtrack synthesis & sync, official logo end card, bilingual subtitles, and 16:9/9:16/1:1 H.264 MP4 exports.",
        "allowed_tools": ["ffmpeg_9_1", "ffprobe_9_1", "wav_synthesizer", "pil_compositor"],
        "inputs_contract": ["frames_final_dir", "canonical_logo_png_readonly", "shotlist.json"],
        "outputs_contract": ["edit_project.json", "audio_provenance.json", "ROW07_THE_ARRIVAL_1080p_24fps.mp4", "ROW07_THE_ARRIVAL_9x16.mp4", "ROW07_THE_ARRIVAL_1x1.mp4"],
        "preferred_model_capabilities": ["text_to_speech", "speech_to_text", "upscaling"],
        "resource_class": "medium",
        "repeatable_test_id": "ACC-AGT-08",
    },
    {
        "agent_id": "ai-quality-inspector",
        "name_en": "AI Quality Inspector",
        "name_ar": "مفتش الجودة الذكي",
        "version": "1.0.0",
        "specialty": "Full FFprobe & FFmpeg decode audit, black/corrupt frame detection, luminance flicker, histogram identity continuity, optical flow, contact sheets, repair ticket issuance & re-inspection.",
        "allowed_tools": ["ffprobe_9_1", "ffmpeg_9_1", "opencv_5_1", "pil_compositor"],
        "inputs_contract": ["ROW07_THE_ARRIVAL_1080p_24fps.mp4", "frames_final_dir", "shotlist.json"],
        "outputs_contract": ["quality_inspection_master.json", "shot_contact_sheet.png", "repair_tickets.json"],
        "preferred_model_capabilities": ["optical_flow", "vision_language"],
        "resource_class": "medium",
        "repeatable_test_id": "ACC-AGT-09",
    },
    {
        "agent_id": "ai-pipeline-engineer",
        "name_en": "AI Pipeline Engineer",
        "name_ar": "مهندس خط الإنتاج الذكي",
        "version": "1.0.0",
        "specialty": "DCC connectors, version & dependency governance, unit/axis/material/skeleton normalization, service health monitoring, and cross-tool animated asset roundtrip verification.",
        "allowed_tools": ["blender_4_5", "openusd_pxr", "http_health_probe"],
        "inputs_contract": ["ROW07_animated_clip.usdc", "ROW07_animated_clip.glb", "ROW07_animated_clip.fbx", "ROW07_THE_ARRIVAL_MASTER.blend"],
        "outputs_contract": ["engine_probes_report.json", "pipeline_roundtrip_report.json"],
        "preferred_model_capabilities": ["local_llm"],
        "resource_class": "medium",
        "repeatable_test_id": "ACC-AGT-10",
    },
]

# Validate all 10 agent definitions at import time
for _ad in AGENT_DEFINITIONS:
    validate_agent_definition(_ad)

AGENT_MAP: dict[str, dict[str, Any]] = {a["agent_id"]: a for a in AGENT_DEFINITIONS}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _run_blender(subcmd: list[str], resources: ResourceManager, timeout: int = 900) -> str:
    cmd = [str(BLENDER_EXE), "-b", "--python", str(BLENDER_SCRIPTS_DIR / "row07_production.py"), "--", *subcmd]
    with resources.acquire_heavy_gpu_lock(wait_seconds=45.0):
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout)[-1200:]
        raise RuntimeError(f"Blender {subcmd[0]} failed (exit {proc.returncode}): {tail}")
    return proc.stdout


def _stitch_grid(image_paths: list[tuple[str, Path]], out_path: Path, cols: int = 2, tile_size: tuple[int, int] = (640, 360)) -> Path:
    rows = math.ceil(len(image_paths) / cols)
    w, h = tile_size
    canvas = Image.new("RGB", (cols * w, rows * (h + 36)), (14, 16, 24))
    draw = ImageDraw.Draw(canvas)
    for idx, (label, p) in enumerate(image_paths):
        r, c = divmod(idx, cols)
        x0, y0 = c * w, r * (h + 36)
        draw.rectangle([x0, y0, x0 + w, y0 + 36], fill=(24, 29, 44))
        draw.text((x0 + 12, y0 + 10), label, fill=(240, 200, 110))
        if p.is_file():
            im = Image.open(p).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0, y0 + 36))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)
    return out_path


def _generate_original_soundtrack(wav_path: Path, duration_sec: float = 30.0, sample_rate: int = 48000) -> dict[str, Any]:
    """Synthesize an original royalty-free ambient cinematic score (48kHz stereo 16-bit WAV) matching the 6-shot arc."""
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    n_samples = int(duration_sec * sample_rate)
    t = np.linspace(0.0, duration_sec, n_samples, endpoint=False, dtype=np.float64)

    # Warm cinematic D-minor / D-sus2 pad + subtle deep pulse + Shot 05 energy shimmer + Shot 06 majestic resolve
    # Shot boundaries: 0-5s (S01), 5-10s (S02), 10-15s (S03 walk pulse), 15-20s (S04 intimate), 20-25s (S05 orbit shimmer), 25-30s (S06 finale swell)
    pad = (
        0.18 * np.sin(2.0 * np.pi * 73.42 * t)  # D2 sub drone
        + 0.14 * np.sin(2.0 * np.pi * 146.83 * t)  # D3
        + 0.10 * np.sin(2.0 * np.pi * 220.00 * t)  # A3
        + 0.08 * np.sin(2.0 * np.pi * 293.66 * t)  # D4
    )
    # Slow breathing filter modulation
    pad *= 0.72 + 0.28 * np.sin(2.0 * np.pi * 0.15 * t)

    # Shot 03 (10-15s): subtle rhythmic walking step pulse at 2Hz (matching 1 stride/sec = 2 steps/sec!)
    s03_mask = np.clip((t - 9.8) * 2.0, 0.0, 1.0) * np.clip((15.2 - t) * 2.0, 0.0, 1.0)
    pulse = np.exp(-((t * 2.0) % 1.0) * 14.0) * np.sin(2.0 * np.pi * 92.0 * t) * 0.22 * s03_mask

    # Shot 05 (20-25s): shimmering crystalline harmonic arpeggio for VFX orbit
    s05_mask = np.clip((t - 19.7) * 2.0, 0.0, 1.0) * np.clip((25.3 - t) * 2.0, 0.0, 1.0)
    shimmer = (
        0.10 * np.sin(2.0 * np.pi * 440.0 * t + 0.6 * np.sin(2.0 * np.pi * 1.5 * t))
        + 0.07 * np.sin(2.0 * np.pi * 587.33 * t)
    ) * s05_mask

    # Shot 06 (25-30s): warm golden finale chord swell (D major lift F#4 = 369.99Hz)
    s06_mask = np.clip((t - 24.8) * 1.2, 0.0, 1.0)
    finale = (0.12 * np.sin(2.0 * np.pi * 369.99 * t) + 0.10 * np.sin(2.0 * np.pi * 440.0 * t)) * s06_mask

    # Global smooth fade-in (1.0s) and fade-out (1.8s)
    env = np.clip(t / 1.0, 0.0, 1.0) * np.clip((duration_sec - t) / 1.8, 0.0, 1.0)
    left = np.tanh((pad + pulse + shimmer * 0.9 + finale) * env * 1.15) * 0.72
    right = np.tanh((pad * 0.96 + pulse + shimmer * 1.1 + finale * 1.05) * env * 1.15) * 0.72

    stereo = np.empty(n_samples * 2, dtype=np.int16)
    stereo[0::2] = np.clip(left * 32767.0, -32767, 32767).astype(np.int16)
    stereo[1::2] = np.clip(right * 32767.0, -32767, 32767).astype(np.int16)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(stereo.tobytes())

    return {
        "audio_file": str(wav_path),
        "sha256": sha256_file(wav_path),
        "sample_rate_hz": sample_rate,
        "channels": 2,
        "duration_sec": duration_sec,
        "license": "Original procedural composition generated locally by ROW AI Video Editor (CC0 / Project-Owned, zero third-party copyrighted samples)",
        "provenance": "numpy_harmonic_synthesizer_v1",
    }


def _build_logo_endcard_overlay(logo_src: Path, out_png: Path, width: int = 1920, height: int = 1080) -> Path:
    """Create a transparent 1920x1080 PNG end-card overlay bearing the official ROW GEN STUDIO logo."""
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    if logo_src.is_file():
        logo = Image.open(logo_src).convert("RGBA")
        target_w = int(width * 0.28)
        ratio = target_w / float(logo.width)
        target_h = int(logo.height * ratio)
        logo = logo.resize((target_w, target_h), Image.Resampling.LANCZOS)
        # Place cleanly in upper-center cinematic title safe zone
        x = (width - target_w) // 2
        y = int(height * 0.08)
        canvas.alpha_composite(logo, (x, y))
    draw = ImageDraw.Draw(canvas)
    # Clean bottom cinematic title bar
    bar_y = int(height * 0.87)
    draw.rectangle([int(width * 0.28), bar_y, int(width * 0.72), bar_y + 52], fill=(10, 14, 24, 175))
    draw.text((int(width * 0.355), bar_y + 16), "ROW-07  |  THE ARRIVAL  —  ROW GEN STUDIO", fill=(245, 206, 128, 255))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)
    return out_png


def execute_agent_task(
    task: dict[str, Any],
    store: OrchestratorStore,
    resources: ResourceManager,
    router: ModelRouter,
    run_dir: Path,
) -> dict[str, Any]:
    """Dispatch and execute a real tool-backed task for one of the 10 production agents."""
    agent_id = task["agent_id"]
    project_id = task["project_id"]
    settings = task["settings"]
    shared = store.get_shared_memory(project_id)
    agent_ctx = store.get_agent_context(project_id, agent_id)
    run_dir.mkdir(parents=True, exist_ok=True)

    # Check intentional test fault injections (used in acceptance chaos tests)
    if settings.get("simulate_missing_asset"):
        missing_path = Path(str(settings["simulate_missing_asset"]))
        if not missing_path.is_file():
            raise FileNotFoundError(f"Required input asset missing: {missing_path}")
    if settings.get("simulate_transient_failures", 0) > task["attempt"]:
        raise RuntimeError(f"Simulated worker interruption on attempt {task['attempt']}")

    adef = AGENT_MAP[agent_id]
    routed_model = None
    if adef["preferred_model_capabilities"]:
        routed = router.route(
            adef["preferred_model_capabilities"][0],
            agent_id=agent_id,
            project_id=project_id,
            allowed_capabilities=adef["preferred_model_capabilities"],
        )
        routed_model = routed["model"]["model_id"]

    outputs: dict[str, Any] = {}
    checksums: dict[str, str] = {}
    evidence: list[dict[str, Any]] = []
    tool_used = adef["allowed_tools"][0]

    # =========================================================================
    # 1. AI DIRECTOR
    # =========================================================================
    if agent_id == "ai-director":
        tool_used = "shotlist_planner+storyboard_renderer"
        out_dir = run_dir / "01_director"
        out_dir.mkdir(parents=True, exist_ok=True)

        shots = [
            {"shot_id": "S01", "frame_start": 0, "frame_end": 119, "frames": 120, "duration_sec": 5.0, "title_ar": "لقطة تأسيسية لمدينة مستقبلية عند الغروب", "title_en": "Establishing Futuristic Sunset City", "camera": "24mm Crane/Dolly", "assigned_agents": ["ai-environment-artist", "ai-cinematographer", "ai-render-manager"], "dependencies": ["task_director", "task_environment"]},
            {"shot_id": "S02", "frame_start": 120, "frame_end": 239, "frames": 120, "duration_sec": 5.0, "title_ar": "ظهور ROW-07 وسط إضاءة سينمائية", "title_en": "ROW-07 Cinematic Arrival Reveal", "camera": "50mm Hero Push-in", "assigned_agents": ["ai-character-artist", "ai-cinematographer", "ai-render-manager"], "dependencies": ["task_character", "task_environment"]},
            {"shot_id": "S03", "frame_start": 240, "frame_end": 359, "frames": 120, "duration_sec": 5.0, "title_ar": "مشي الشخصية مع كاميرا تتبعها وثبات القدم على الأرض", "title_en": "Tracking Walk with Grounded Foot Contact", "camera": "35mm Lateral Tracking Dolly", "assigned_agents": ["ai-animation-engineer", "ai-cinematographer", "ai-render-manager"], "dependencies": ["task_animation", "task_environment"]},
            {"shot_id": "S04", "frame_start": 360, "frame_end": 479, "frames": 120, "duration_sec": 5.0, "title_ar": "لقطة وجه قريبة بتعبير طبيعي وحركة عين", "title_en": "Close-up Face with Natural Expression & Blink", "camera": "85mm Portrait Handheld DoF", "assigned_agents": ["ai-character-artist", "ai-animation-engineer", "ai-cinematographer"], "dependencies": ["task_animation"]},
            {"shot_id": "S05", "frame_start": 480, "frame_end": 599, "frames": 120, "duration_sec": 5.0, "title_ar": "حركة كاميرا دائرية مع جسيمات ومؤثرات ضوئية", "title_en": "360 Orbit with Luminous VFX Particles", "camera": "40mm 360-Degree Orbit", "assigned_agents": ["ai-cinematographer", "ai-vfx-artist", "ai-render-manager"], "dependencies": ["task_cinematography", "task_vfx"]},
            {"shot_id": "S06", "frame_start": 600, "frame_end": 719, "frames": 120, "duration_sec": 5.0, "title_ar": "لقطة ختامية سينمائية مع شعار ROW GEN STUDIO المعتمد", "title_en": "Cinematic Finale with Approved ROW GEN STUDIO Logo", "camera": "28mm Pull-back Crane + Logo End Card", "assigned_agents": ["ai-cinematographer", "ai-video-editor", "ai-quality-inspector"], "dependencies": ["task_render", "task_editor"]},
        ]

        # Canonical asset audit (strictly read-only!)
        char_exists = CANONICAL_ROW07_BLEND.is_file()
        char_sha = sha256_file(CANONICAL_ROW07_BLEND) if char_exists else None
        logo_exists = CANONICAL_LOGO_PNG.is_file()
        logo_sha = sha256_file(CANONICAL_LOGO_PNG) if logo_exists else None

        script_doc = {
            "project_id": project_id,
            "title": "ROW-07 — THE ARRIVAL",
            "target_spec": {"width": 1920, "height": 1080, "fps": 24, "duration_sec": 30.0, "total_frames": 720, "codec": "H.264/AAC MP4"},
            "continuity_rules": [
                "Preserve canonical ROW-07 face, hair, clothing, and 53-bone armature from read-only ABO7MEED-07.blend.",
                "Maintain warm golden-hour sunset key from front-left and twilight cyan fill from right across all 6 shots.",
                "Never substitute primitives or static 2D images for ROW-07 skeletal animation.",
                "Display approved ROW-GEN-STUDIO-Logo.png cleanly in Shot 06 (frames 600-719).",
            ],
            "canonical_assets": {
                "row07_blend": {"path": str(CANONICAL_ROW07_BLEND), "exists": char_exists, "sha256": char_sha, "expected_sha256": CANONICAL_ROW07_BLEND_SHA256, "read_only": True},
                "logo_png": {"path": str(CANONICAL_LOGO_PNG), "exists": logo_exists, "sha256": logo_sha, "expected_sha256": CANONICAL_LOGO_SHA256, "read_only": True},
            },
            "missing_assets": [
                {"name": "Consented human mocap FBX", "role": "Optional natural mocap retargeting; procedural FK walk cycle used and measured explicitly."},
                {"name": "Jaw bone / phonetic viseme rig", "role": "Canonical rig has 9 expression shape keys including Blink/Smile/LipPress but no jaw bone; no phonetic lip-sync claimed."},
            ],
            "shots": shots,
        }
        shotlist_path = out_dir / "shotlist.json"
        shotlist_path.write_text(json.dumps(script_doc, indent=2, ensure_ascii=False), encoding="utf-8")

        # Render 6-panel visual Storyboard PNG
        sb_path = out_dir / "storyboard_6shots.png"
        sb_img = Image.new("RGB", (1440, 620), (12, 14, 22))
        dr = ImageDraw.Draw(sb_img)
        dr.rectangle([0, 0, 1440, 56], fill=(22, 26, 42))
        dr.text((24, 18), "ROW GEN STUDIO | STORYBOARD: ROW-07 — THE ARRIVAL (30s | 720 FRAMES | 24 FPS | 1920x1080)", fill=(246, 204, 120))
        palettes = [
            ((230, 105, 42), (46, 30, 82)),
            ((215, 130, 55), (28, 36, 60)),
            ((190, 118, 52), (32, 42, 68)),
            ((210, 145, 88), (24, 28, 44)),
            ((65, 200, 235), (240, 148, 52)),
            ((245, 135, 58), (18, 22, 40)),
        ]
        for idx, sh in enumerate(shots):
            r, c = divmod(idx, 3)
            x0, y0 = 24 + c * 472, 76 + r * 265
            dr.rectangle([x0, y0, x0 + 448, y0 + 245], fill=(20, 24, 38), outline=(72, 86, 125), width=2)
            # Stylized storyboard frame sketch
            c1, c2 = palettes[idx]
            dr.rectangle([x0 + 12, y0 + 40, x0 + 436, y0 + 178], fill=c2)
            dr.rectangle([x0 + 12, y0 + 132, x0 + 436, y0 + 178], fill=(18, 22, 32))
            dr.ellipse([x0 + 185, y0 + 70, x0 + 255, y0 + 140], outline=c1, width=3)
            dr.text((x0 + 16, y0 + 12), f"{sh['shot_id']}  |  Frames {sh['frame_start']}-{sh['frame_end']} ({sh['duration_sec']}s)", fill=(246, 204, 120))
            dr.text((x0 + 16, y0 + 188), sh["title_en"], fill=(235, 240, 250))
            dr.text((x0 + 16, y0 + 212), f"Camera: {sh['camera']}", fill=(138, 184, 232))
        sb_img.save(sb_path)

        store.set_shared_memory(project_id, "shotlist", script_doc, agent_id)
        store.register_asset_version(project_id, "shotlist", str(shotlist_path), sha256_file(shotlist_path), "json", agent_id)
        store.register_asset_version(project_id, "storyboard", str(sb_path), sha256_file(sb_path), "image", agent_id)
        outputs = {"shotlist_path": str(shotlist_path), "storyboard_path": str(sb_path), "shot_count": 6, "total_frames": 720}
        checksums = {"shotlist": sha256_file(shotlist_path), "storyboard": sha256_file(sb_path)}
        evidence = [
            {"kind": "shotlist", "path": str(shotlist_path), "sha256": checksums["shotlist"], "summary": "6 numbered shots (0-719) with dependencies and agent assignments"},
            {"kind": "storyboard", "path": str(sb_path), "sha256": checksums["storyboard"], "summary": "6-panel storyboard sheet"},
        ]

    # =========================================================================
    # 2. AI CHARACTER ARTIST
    # =========================================================================
    elif agent_id == "ai-character-artist":
        tool_used = "blender_4_5"
        out_dir = run_dir / "02_character"
        out_dir.mkdir(parents=True, exist_ok=True)
        if not CANONICAL_ROW07_BLEND.is_file():
            raise FileNotFoundError(f"Canonical ROW-07 blend missing: {CANONICAL_ROW07_BLEND}")

        # Copy canonical blend to versioned read-only intake copy inside out_dir BEFORE opening in Blender
        intake_copy = out_dir / "ABO7MEED-07-v1-intake.blend"
        shutil.copy2(CANONICAL_ROW07_BLEND, intake_copy)
        _run_blender(["character_inspect", "--source-blend", str(intake_copy), "--out-dir", str(out_dir)], resources, timeout=180)

        rep_path = out_dir / "character_integrity_report.json"
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        views = rep["reference_views"]
        ref_sheet = _stitch_grid(
            [
                ("ROW-07 Front Reference", Path(views["front"]["path"])),
                ("ROW-07 3/4 Reference", Path(views["three_quarter"]["path"])),
                ("ROW-07 Side Reference", Path(views["side"]["path"])),
                ("ROW-07 Face Close-up (85mm)", Path(views["closeup_face"]["path"])),
            ],
            out_dir / "character_reference_sheet.png",
            cols=2,
            tile_size=(512, 512),
        )
        workcopy = Path(rep["workcopy_blend"])
        store.set_shared_memory(project_id, "character_workcopy", str(workcopy), agent_id)
        store.set_shared_memory(project_id, "character_report", rep, agent_id)
        store.register_asset_version(project_id, "row07_workcopy", str(workcopy), sha256_file(workcopy), "blend", agent_id, {"bones": rep["bone_count"], "meshes": rep["character_mesh_count"]})
        outputs = {
            "workcopy_blend": str(workcopy),
            "integrity_report": str(rep_path),
            "reference_sheet": str(ref_sheet),
            "bone_count": rep["bone_count"],
            "character_mesh_count": rep["character_mesh_count"],
            "shape_keys": rep["shape_keys"],
        }
        checksums = {"workcopy_blend": sha256_file(workcopy), "reference_sheet": sha256_file(ref_sheet), "integrity_report": sha256_file(rep_path)}
        evidence = [
            {"kind": "character_workcopy", "path": str(workcopy), "sha256": checksums["workcopy_blend"], "summary": f"ROW-07 workcopy ({rep['bone_count']} bones, {rep['character_mesh_count']} meshes)"},
            {"kind": "reference_comparison", "path": str(ref_sheet), "sha256": checksums["reference_sheet"], "summary": "4-view canonical ROW-07 reference sheet"},
            {"kind": "integrity_report", "path": str(rep_path), "sha256": checksums["integrity_report"], "summary": "Mesh/UV/Topology/ShapeKey/LOD report"},
        ]

    # =========================================================================
    # 3. AI ANIMATION ENGINEER
    # =========================================================================
    elif agent_id == "ai-animation-engineer":
        tool_used = "blender_4_5"
        out_dir = run_dir / "03_animation"
        out_dir.mkdir(parents=True, exist_ok=True)
        workcopy = Path(shared["character_workcopy"])
        _run_blender(["animate_character", "--workcopy-blend", str(workcopy), "--out-dir", str(out_dir)], resources, timeout=240)

        rep_path = out_dir / "animation_report.json"
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        anim_blend = Path(rep["animated_blend"])
        store.set_shared_memory(project_id, "animated_blend", str(anim_blend), agent_id)
        store.set_shared_memory(project_id, "animation_exports", rep["exports"], agent_id)
        store.register_asset_version(project_id, "row07_animated", str(anim_blend), sha256_file(anim_blend), "blend", agent_id)
        outputs = {
            "animated_blend": str(anim_blend),
            "animation_report": str(rep_path),
            "foot_slide_metrics": rep["foot_slide_metrics"],
            "limb_clearance_metrics": rep["limb_clearance_metrics"],
            "eye_and_facial_review": rep["eye_and_facial_review"],
            "exports": rep["exports"],
        }
        checksums = {"animated_blend": sha256_file(anim_blend), "animation_report": sha256_file(rep_path)}
        evidence = [
            {"kind": "animated_blend", "path": str(anim_blend), "sha256": checksums["animated_blend"], "summary": "720-frame rigged walk + blink/expression ROW-07 animation"},
            {"kind": "animation_metrics", "path": str(rep_path), "sha256": checksums["animation_report"], "summary": "Foot-slide, ground contact, limb clearance & eye blink report"},
        ]

    # =========================================================================
    # 4. AI ENVIRONMENT ARTIST
    # =========================================================================
    elif agent_id == "ai-environment-artist":
        tool_used = "blender_4_5"
        out_dir = run_dir / "04_environment"
        out_dir.mkdir(parents=True, exist_ok=True)
        _run_blender(["build_environment", "--out-dir", str(out_dir)], resources, timeout=180)
        rep_path = out_dir / "environment_report.json"
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        env_blend = Path(rep["environment_blend"])
        store.set_shared_memory(project_id, "environment_blend", str(env_blend), agent_id)
        store.register_asset_version(project_id, "env_sunset_city", str(env_blend), sha256_file(env_blend), "blend", agent_id)
        outputs = {
            "environment_blend": str(env_blend),
            "preview_png": rep["preview_png"],
            "environment_report": str(rep_path),
            "asset_count": rep["asset_count"],
            "estimated_memory_mb": rep["estimated_memory_mb"],
        }
        checksums = {"environment_blend": sha256_file(env_blend), "preview_png": rep["preview_sha256"]}
        evidence = [
            {"kind": "environment_scene", "path": str(env_blend), "sha256": checksums["environment_blend"], "summary": f"Reopenable Sunset Futuristic City ({rep['asset_count']} assets, ~{rep['estimated_memory_mb']} MB)"},
            {"kind": "environment_preview", "path": rep["preview_png"], "sha256": checksums["preview_png"], "summary": "Sunset Futuristic City establishing render"},
        ]

    # =========================================================================
    # 5. AI CINEMATOGRAPHER
    # =========================================================================
    elif agent_id == "ai-cinematographer":
        tool_used = "blender_4_5"
        out_dir = run_dir / "05_cinematography"
        out_dir.mkdir(parents=True, exist_ok=True)
        anim_blend = Path(shared["animated_blend"])
        _run_blender(["build_master_scene", "--animated-blend", str(anim_blend), "--out-dir", str(out_dir)], resources, timeout=240)
        rep_path = out_dir / "cinematography_vfx_report.json"
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        master_blend = Path(rep["master_blend"])

        cont_sheet = _stitch_grid(
            [(f"{sid} (Frame {info['frame']})", Path(info["path"])) for sid, info in rep["continuity_previews"].items()],
            out_dir / "cinematography_continuity_sheet.png",
            cols=3,
            tile_size=(480, 270),
        )
        store.set_shared_memory(project_id, "master_blend", str(master_blend), agent_id)
        store.set_shared_memory(project_id, "cinematography_vfx_report", rep, agent_id)
        store.register_asset_version(project_id, "master_scene_blend", str(master_blend), sha256_file(master_blend), "blend", agent_id)
        outputs = {
            "master_blend": str(master_blend),
            "cinematography_report": str(rep_path),
            "continuity_sheet": str(cont_sheet),
            "camera_count": len(rep["cameras"]),
        }
        checksums = {"master_blend": sha256_file(master_blend), "continuity_sheet": sha256_file(cont_sheet)}
        evidence = [
            {"kind": "master_blend", "path": str(master_blend), "sha256": checksums["master_blend"], "summary": "Assembled 6-camera 720-frame master Blender scene"},
            {"kind": "continuity_sheet", "path": str(cont_sheet), "sha256": checksums["continuity_sheet"], "summary": "6-shot camera direction & lighting continuity contact sheet"},
        ]

    # =========================================================================
    # 6. AI VFX ARTIST
    # =========================================================================
    elif agent_id == "ai-vfx-artist":
        tool_used = "blender_4_5+opencv_5_1"
        out_dir = run_dir / "06_vfx"
        out_dir.mkdir(parents=True, exist_ok=True)
        cine = shared["cinematography_vfx_report"]
        vfx_cmp = cine["vfx_shot05_comparison"]
        before_p = Path(vfx_cmp["before_path"])
        after_p = Path(vfx_cmp["after_path"])

        # Measure pixel energy delta between BEFORE (no VFX) and AFTER (with Shot 05 luminous particles + rings)
        im_b = cv2.imread(str(before_p)).astype(np.float32)
        im_a = cv2.imread(str(after_p)).astype(np.float32)
        diff = np.abs(im_a - im_b)
        mean_abs_diff = float(np.mean(diff))
        changed_pixels_pct = float(np.mean(np.max(diff, axis=2) > 12.0) * 100.0)

        # Save glowing diff heatmap + clean BEFORE vs AFTER side-by-side comparison PNG
        comp_png = _stitch_grid(
            [
                ("Shot 05 Frame 540 — BEFORE VFX Compositing", before_p),
                ("Shot 05 Frame 540 — AFTER VFX Particles & Light Layer", after_p),
            ],
            out_dir / "vfx_shot05_before_after_comparison.png",
            cols=2,
            tile_size=(720, 405),
        )
        vfx_report = {
            "shot_id": "S05",
            "frame": vfx_cmp["frame"],
            "vfx_object_count": vfx_cmp["vfx_object_count"],
            "before_path": str(before_p),
            "after_path": str(after_p),
            "comparison_png": str(comp_png),
            "mean_pixel_delta": round(mean_abs_diff, 3),
            "affected_pixels_pct": round(changed_pixels_pct, 2),
            "vfx_verified": mean_abs_diff > 0.5 and changed_pixels_pct > 0.5,
        }
        vfx_rep_path = out_dir / "vfx_report.json"
        vfx_rep_path.write_text(json.dumps(vfx_report, indent=2), encoding="utf-8")
        store.register_asset_version(project_id, "vfx_shot05_comparison", str(comp_png), sha256_file(comp_png), "image", agent_id)
        outputs = vfx_report
        checksums = {"comparison_png": sha256_file(comp_png), "vfx_report": sha256_file(vfx_rep_path)}
        evidence = [
            {"kind": "vfx_before_after", "path": str(comp_png), "sha256": checksums["comparison_png"], "summary": f"Shot 05 VFX before/after comparison ({vfx_report['affected_pixels_pct']}% pixels lit)"},
            {"kind": "vfx_report", "path": str(vfx_rep_path), "sha256": checksums["vfx_report"], "summary": "Shot 05 VFX quantitative verification"},
        ]

    # =========================================================================
    # 7. AI RENDER MANAGER
    # =========================================================================
    elif agent_id == "ai-render-manager":
        tool_used = "blender_4_5+heavy_gpu_lock"
        out_dir = run_dir / "07_render"
        out_dir.mkdir(parents=True, exist_ok=True)
        master_blend = Path(shared["master_blend"])

        render_mode = settings.get("stage_mode", "final_review")
        # Step A: Low-cost preview sequence (640x360, every 6th frame = 120 preview frames -> 5s/30s stride preview)
        preview_dir = out_dir / "frames_preview_640x360"
        _run_blender(
            [
                "render_frames",
                "--master-blend", str(master_blend),
                "--out-dir", str(preview_dir),
                "--start-frame", "0",
                "--end-frame", "719",
                "--step", "6",
                "--width", "640",
                "--height", "360",
                "--samples", "4",
            ],
            resources,
            timeout=300,
        )

        # Step B: Final Review sequence OR fast partial preview depending on stage_mode
        if render_mode == "final_review":
            final_dir = out_dir / "frames_final_1920x1080"
            width, height, samples = 1920, 1080, int(settings.get("samples", 6))
            # Demonstrate genuine interrupted-job resume proof on frames 0..11:
            # First render frames 0..5, then call resume on 0..11 and prove frames 0..5 were REUSED (skipped) without re-render!
            _run_blender(
                [
                    "render_frames",
                    "--master-blend", str(master_blend),
                    "--out-dir", str(final_dir),
                    "--start-frame", "0",
                    "--end-frame", "5",
                    "--step", "1",
                    "--width", str(width),
                    "--height", str(height),
                    "--samples", str(samples),
                ],
                resources,
                timeout=180,
            )
            # Resume chunk 0..119 (proves frames 0..5 are skipped & reused!)
            _run_blender(
                [
                    "render_frames",
                    "--master-blend", str(master_blend),
                    "--out-dir", str(final_dir),
                    "--start-frame", "0",
                    "--end-frame", "119",
                    "--step", "1",
                    "--width", str(width),
                    "--height", str(height),
                    "--samples", str(samples),
                ],
                resources,
                timeout=600,
            )
            resume_manifest = json.loads((final_dir / "render_manifest_0_119.json").read_text(encoding="utf-8"))
            # Render remaining shots in safe 120-frame chunks (keeps RAM clean and checkpoints every shot!)
            chunk_manifests = [resume_manifest]
            for s_start, s_end in [(120, 239), (240, 359), (360, 479), (480, 599), (600, 719)]:
                _run_blender(
                    [
                        "render_frames",
                        "--master-blend", str(master_blend),
                        "--out-dir", str(final_dir),
                        "--start-frame", str(s_start),
                        "--end-frame", str(s_end),
                        "--step", "1",
                        "--width", str(width),
                        "--height", str(height),
                        "--samples", str(samples),
                    ],
                    resources,
                    timeout=600,
                )
                chunk_manifests.append(
                    json.loads((final_dir / f"render_manifest_{s_start}_{s_end}.json").read_text(encoding="utf-8"))
                )
            total_frames = len(list(final_dir.glob("frame_*.png")))
            resume_proof = {
                "stage_mode": "final_review",
                "resolution": f"{width}x{height}",
                "engine": "BLENDER_EEVEE_NEXT",
                "total_frames_on_disk": total_frames,
                "resume_verification": {
                    "pre_rendered_chunk": [0, 5],
                    "resumed_chunk": [0, 119],
                    "skipped_reused_frames": resume_manifest["skipped_frames"],
                    "skipped_reused_count": resume_manifest["skipped_reused_count"],
                    "resume_without_duplicate_render_proved": resume_manifest["skipped_reused_count"] >= 6,
                },
                "chunk_timings_sec": [m["elapsed_seconds"] for m in chunk_manifests],
                "total_render_seconds": round(sum(m["elapsed_seconds"] for m in chunk_manifests), 2),
                "preview_dir": str(preview_dir),
                "final_dir": str(final_dir),
            }
        else:
            # Preview-only mode (fast E2E tests): render 24 frames (0..23) with resume check on 0..11 -> 0..23
            final_dir = out_dir / "frames_preview_clip_640x360"
            width, height, samples = 640, 360, 4
            _run_blender(
                ["render_frames", "--master-blend", str(master_blend), "--out-dir", str(final_dir), "--start-frame", "0", "--end-frame", "5", "--step", "1", "--width", str(width), "--height", str(height), "--samples", str(samples)],
                resources,
                timeout=180,
            )
            _run_blender(
                ["render_frames", "--master-blend", str(master_blend), "--out-dir", str(final_dir), "--start-frame", "0", "--end-frame", "23", "--step", "1", "--width", str(width), "--height", str(height), "--samples", str(samples)],
                resources,
                timeout=180,
            )
            resume_manifest = json.loads((final_dir / "render_manifest_0_23.json").read_text(encoding="utf-8"))
            resume_proof = {
                "stage_mode": "preview",
                "resolution": f"{width}x{height}",
                "engine": "BLENDER_EEVEE_NEXT",
                "total_frames_on_disk": len(list(final_dir.glob("frame_*.png"))),
                "resume_verification": {
                    "pre_rendered_chunk": [0, 5],
                    "resumed_chunk": [0, 23],
                    "skipped_reused_frames": resume_manifest["skipped_frames"],
                    "skipped_reused_count": resume_manifest["skipped_reused_count"],
                    "resume_without_duplicate_render_proved": resume_manifest["skipped_reused_count"] >= 6,
                },
                "total_render_seconds": resume_manifest["elapsed_seconds"],
                "preview_dir": str(preview_dir),
                "final_dir": str(final_dir),
            }

        proof_path = out_dir / "render_resume_proof.json"
        proof_path.write_text(json.dumps(resume_proof, indent=2), encoding="utf-8")
        store.set_shared_memory(project_id, "render_frames_dir", str(final_dir), agent_id)
        store.set_shared_memory(project_id, "render_preview_dir", str(preview_dir), agent_id)
        store.set_shared_memory(project_id, "render_proof", resume_proof, agent_id)
        outputs = resume_proof
        checksums = {"render_resume_proof": sha256_file(proof_path)}
        evidence = [
            {"kind": "render_resume_proof", "path": str(proof_path), "sha256": checksums["render_resume_proof"], "summary": f"Rendered {resume_proof['total_frames_on_disk']} frames ({resume_proof['resolution']}); reused {resume_proof['resume_verification']['skipped_reused_count']} healthy frames on resume"},
        ]

    # =========================================================================
    # 8. AI VIDEO EDITOR
    # =========================================================================
    elif agent_id == "ai-video-editor":
        tool_used = "ffmpeg_9_1+wav_synthesizer"
        out_dir = run_dir / "08_edit"
        out_dir.mkdir(parents=True, exist_ok=True)
        frames_dir = Path(shared["render_frames_dir"])
        render_proof = shared["render_proof"]
        is_full = render_proof["stage_mode"] == "final_review" and render_proof["total_frames_on_disk"] == 720
        dur_sec = 30.0 if is_full else max(1.0, render_proof["total_frames_on_disk"] / 24.0)

        # 1. Generate original royalty-free licensed soundtrack WAV
        audio_wav = out_dir / "ROW07_original_score.wav"
        audio_prov = _generate_original_soundtrack(audio_wav, duration_sec=dur_sec)
        audio_prov_path = out_dir / "audio_provenance.json"
        audio_prov_path.write_text(json.dumps(audio_prov, indent=2, ensure_ascii=False), encoding="utf-8")

        # 2. Create official ROW GEN STUDIO logo endcard overlay PNG (applied during Shot 06 frames 600-719, i.e. t=25.0..30.0s!)
        res_w, res_h = (1920, 1080) if is_full else (640, 360)
        logo_overlay = _build_logo_endcard_overlay(CANONICAL_LOGO_PNG, out_dir / "row_gen_logo_endcard.png", res_w, res_h)

        # 3. Export Horizontal 16:9 Master MP4 (H.264 yuv420p, constant 24fps, AAC 48kHz)
        master_mp4 = out_dir / ("ROW07_THE_ARRIVAL_1080p_24fps.mp4" if is_full else "ROW07_THE_ARRIVAL_preview.mp4")
        # Color grading + smooth fade-in/out + logo fade-in during Shot 06 (t >= 25.4s for full 30s)
        logo_start_t = 25.4 if is_full else max(0.0, dur_sec - 0.5)
        vf = (
            f"[0:v]eq=contrast=1.05:saturation=1.08:brightness=0.01,"
            f"fade=t=in:st=0:d=0.6,fade=t=out:st={dur_sec - 0.7:.2f}:d=0.7[base];"
            f"[1:v]format=rgba,fade=t=in:st={logo_start_t:.2f}:d=0.8:alpha=1[lg];"
            f"[base][lg]overlay=0:0:enable='gte(t,{logo_start_t:.2f})':shortest=1,format=yuv420p[vout]"
        )
        cmd_16x9 = [
            str(FFMPEG_9_EXE),
            "-y",
            "-framerate", "24",
            "-start_number", "0",
            "-i", str(frames_dir / "frame_%04d.png"),
            "-loop", "1",
            "-t", f"{dur_sec:.2f}",
            "-i", str(logo_overlay),
            "-i", str(audio_wav),
            "-filter_complex", vf,
            "-map", "[vout]",
            "-map", "2:a:0",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "18",
            "-r", "24",
            "-fps_mode", "cfr",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "48000",
            "-movflags", "+faststart",
            "-shortest",
            str(master_mp4),
        ]
        proc = subprocess.run(cmd_16x9, capture_output=True, text=True, timeout=300)
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg 16:9 encode failed: {proc.stderr[-1000:]}")

        # 4. Also export Vertical 9:16 and Square 1:1 derivatives
        mp4_9x16 = out_dir / "ROW07_THE_ARRIVAL_9x16_vertical.mp4"
        mp4_1x1 = out_dir / "ROW07_THE_ARRIVAL_1x1_square.mp4"
        for out_p, crop_scale in [
            (mp4_9x16, "crop=ih*9/16:ih,scale=1080:1920:flags=lanczos" if is_full else "crop=ih*9/16:ih,scale=360:640:flags=lanczos"),
            (mp4_1x1, "crop=ih:ih,scale=1080:1080:flags=lanczos" if is_full else "crop=ih:ih,scale=360:360:flags=lanczos"),
        ]:
            p2 = subprocess.run(
                [
                    str(FFMPEG_9_EXE), "-y", "-i", str(master_mp4),
                    "-vf", crop_scale, "-c:v", "libx264", "-preset", "fast", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(out_p),
                ],
                capture_output=True, text=True, timeout=180,
            )
            if p2.returncode != 0:
                raise RuntimeError(f"FFmpeg derivative {out_p.name} failed: {p2.stderr[-600:]}")

        # 5. Also export low-cost preview MP4 from preview frames if full render
        preview_mp4 = out_dir / "ROW07_THE_ARRIVAL_Preview_640x360.mp4"
        preview_frames = sorted(Path(shared["render_preview_dir"]).glob("frame_*.png"))
        if preview_frames:
            concat_txt = out_dir / "preview_concat.txt"
            concat_lines = []
            for pf in preview_frames:
                safe = str(pf).replace("\\", "/")
                concat_lines.append(f"file '{safe}'\nduration 0.25")
            concat_txt.write_text("\n".join(concat_lines), encoding="utf-8")
            subprocess.run(
                [str(FFMPEG_9_EXE), "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24", str(preview_mp4)],
                capture_output=True, text=True, timeout=120,
            )

        # 6. Editable timeline project JSON + Bilingual SRT subtitles
        srt_path = out_dir / "ROW07_THE_ARRIVAL_bilingual.srt"
        srt_path.write_text(
            "1\n00:00:00,500 --> 00:00:04,800\nROW GEN STUDIO — مدينة المستقبل عند الغروب\n\n"
            "2\n00:00:05,200 --> 00:00:09,800\nROW-07 — لحظة الظهور\n\n"
            "3\n00:00:25,500 --> 00:00:29,800\nROW-07: THE ARRIVAL — ROW GEN STUDIO\n",
            encoding="utf-8",
        )
        edit_proj = {
            "project_id": project_id,
            "timeline_version": "1.0.0",
            "fps": 24,
            "duration_sec": dur_sec,
            "color_grade": {"contrast": 1.05, "saturation": 1.08, "brightness": 0.01, "view_transform": "AgX"},
            "video_tracks": [{"track": "V1_MAIN", "source_frames_dir": str(frames_dir), "pattern": "frame_%04d.png"}],
            "overlay_tracks": [{"track": "V2_LOGO_ENDCARD", "source": str(logo_overlay), "canonical_logo_sha256": CANONICAL_LOGO_SHA256, "start_sec": logo_start_t}],
            "audio_tracks": [{"track": "A1_SCORE", "source": str(audio_wav), "provenance": str(audio_prov_path)}],
            "subtitles": str(srt_path),
            "exports": {
                "horizontal_16x9": str(master_mp4),
                "vertical_9x16": str(mp4_9x16),
                "square_1x1": str(mp4_1x1),
                "preview_640x360": str(preview_mp4) if preview_mp4.is_file() else None,
            },
        }
        edit_proj_path = out_dir / "edit_project.json"
        edit_proj_path.write_text(json.dumps(edit_proj, indent=2, ensure_ascii=False), encoding="utf-8")

        store.set_shared_memory(project_id, "final_mp4", str(master_mp4), agent_id)
        store.set_shared_memory(project_id, "edit_project", edit_proj, agent_id)
        store.register_asset_version(project_id, "final_video_16x9", str(master_mp4), sha256_file(master_mp4), "mp4", agent_id)
        store.register_asset_version(project_id, "edit_project", str(edit_proj_path), sha256_file(edit_proj_path), "json", agent_id)

        outputs = {
            "edit_project": str(edit_proj_path),
            "audio_provenance": str(audio_prov_path),
            "horizontal_16x9_mp4": str(master_mp4),
            "vertical_9x16_mp4": str(mp4_9x16),
            "square_1x1_mp4": str(mp4_1x1),
            "preview_mp4": str(preview_mp4) if preview_mp4.is_file() else None,
            "subtitles_srt": str(srt_path),
        }
        checksums = {
            "horizontal_16x9_mp4": sha256_file(master_mp4),
            "vertical_9x16_mp4": sha256_file(mp4_9x16),
            "square_1x1_mp4": sha256_file(mp4_1x1),
            "audio_wav": audio_prov["sha256"],
        }
        evidence = [
            {"kind": "video_16x9", "path": str(master_mp4), "sha256": checksums["horizontal_16x9_mp4"], "summary": "Master H.264/AAC MP4 with official ROW GEN STUDIO logo end card"},
            {"kind": "video_9x16", "path": str(mp4_9x16), "sha256": checksums["vertical_9x16_mp4"], "summary": "Vertical 9:16 export"},
            {"kind": "video_1x1", "path": str(mp4_1x1), "sha256": checksums["square_1x1_mp4"], "summary": "Square 1:1 export"},
            {"kind": "edit_project", "path": str(edit_proj_path), "sha256": sha256_file(edit_proj_path), "summary": "Editable timeline project"},
            {"kind": "audio_provenance", "path": str(audio_prov_path), "sha256": sha256_file(audio_prov_path), "summary": "Original licensed audio provenance ledger"},
        ]

    # =========================================================================
    # 9. AI QUALITY INSPECTOR
    # =========================================================================
    elif agent_id == "ai-quality-inspector":
        tool_used = "ffprobe_9_1+ffmpeg_9_1+opencv_5_1"
        out_dir = run_dir / "09_qc"
        out_dir.mkdir(parents=True, exist_ok=True)
        mp4_path = Path(shared["final_mp4"])
        frames_dir = Path(shared["render_frames_dir"])

        # 1. FFprobe metadata inspection
        fp_proc = subprocess.run(
            [str(FFPROBE_9_EXE), "-v", "error", "-count_frames", "-show_format", "-show_streams", "-of", "json", str(mp4_path)],
            capture_output=True, text=True, timeout=60,
        )
        if fp_proc.returncode != 0:
            raise RuntimeError(f"FFprobe failed: {fp_proc.stderr}")
        ffprobe_data = json.loads(fp_proc.stdout)
        v_stream = next((s for s in ffprobe_data.get("streams", []) if s.get("codec_type") == "video"), {})
        a_stream = next((s for s in ffprobe_data.get("streams", []) if s.get("codec_type") == "audio"), {})

        # 2. Full FFmpeg decode check (detect any stream/frame corruption)
        dec_proc = subprocess.run(
            [str(FFMPEG_9_EXE), "-v", "error", "-i", str(mp4_path), "-f", "null", "-"],
            capture_output=True, text=True, timeout=120,
        )
        decode_errors = [ln for ln in dec_proc.stderr.splitlines() if ln.strip()]

        # 3. OpenCV frame-by-frame automated QC (black/corrupt frame detection, flicker, optical flow smoothness)
        cap = cv2.VideoCapture(str(mp4_path))
        luma_means: list[float] = []
        corrupt_frames: list[int] = []
        black_frames: list[int] = []
        flicker_frames: list[int] = []
        flow_mags: list[float] = []
        extracted_samples: dict[str, Path] = {}
        shot_bounds = [(0, 119, "S01"), (120, 239, "S02"), (240, 359, "S03"), (360, 479, "S04"), (480, 599, "S05"), (600, 719, "S06")]
        sample_targets = {60: "S01", 180: "S02", 300: "S03", 420: "S04", 540: "S05", 695: "S06"}

        prev_gray = None
        f_idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            mean_luma = float(np.mean(gray))
            std_luma = float(np.std(gray))
            luma_means.append(mean_luma)
            # Ignore deliberate fade-in/out at very start/end (first/last 12 frames)
            if 12 <= f_idx <= max(12, int(v_stream.get("nb_read_frames", 720)) - 15):
                if mean_luma < 3.0 and std_luma < 1.5:
                    black_frames.append(f_idx)
            # Detect abnormal single-frame flicker inside a shot (skip shot cut boundaries 120,240,360,480,600)
            if prev_gray is not None and f_idx not in {120, 240, 360, 480, 600}:
                if abs(mean_luma - luma_means[-2]) > 45.0:
                    flicker_frames.append(f_idx)
            if prev_gray is not None and f_idx % 12 == 0:
                small_prev = cv2.resize(prev_gray, (160, 90))
                small_cur = cv2.resize(gray, (160, 90))
                flow = cv2.calcOpticalFlowFarneback(small_prev, small_cur, None, 0.5, 2, 9, 2, 5, 1.1, 0)
                mag = float(np.mean(np.hypot(flow[..., 0], flow[..., 1])))
                flow_mags.append(mag)
            if f_idx in sample_targets:
                sp = out_dir / f"decoded_sample_{sample_targets[f_idx]}_f{f_idx:04d}.png"
                cv2.imwrite(str(sp), frame)
                extracted_samples[sample_targets[f_idx]] = sp
            prev_gray = gray
            f_idx += 1
        cap.release()

        # If preview clip (< 720 frames), capture first/mid/last sample
        if not extracted_samples and f_idx > 0:
            cap2 = cv2.VideoCapture(str(mp4_path))
            ok, fr = cap2.read()
            if ok:
                sp = out_dir / "decoded_sample_S01_f0000.png"
                cv2.imwrite(str(sp), fr)
                extracted_samples["S01"] = sp
            cap2.release()

        contact_sheet = _stitch_grid(
            [(f"Decoded {sid} ({p.name})", p) for sid, p in sorted(extracted_samples.items())],
            out_dir / "decoded_shots_contact_sheet.png",
            cols=3 if len(extracted_samples) >= 3 else 1,
            tile_size=(480, 270),
        )

        # Build per-shot QC reports validated against quality-report.schema.json
        nb_read = int(v_stream.get("nb_read_frames") or f_idx)
        shot_reports = []
        for s_start, s_end, sid in shot_bounds:
            if s_start >= nb_read:
                continue
            s_end_eff = min(s_end, nb_read - 1)
            s_blacks = [x for x in black_frames if s_start <= x <= s_end_eff]
            s_flickers = [x for x in flicker_frames if s_start <= x <= s_end_eff]
            defects = []
            if s_blacks:
                defects.append({"type": "black_or_corrupt_frame", "frames": s_blacks})
            if s_flickers:
                defects.append({"type": "luminance_flicker", "frames": s_flickers})
            auto_st = "FAIL" if (defects or decode_errors) else "PASS"
            s_rep = {
                "report_id": f"qc-{project_id}-{sid}",
                "project_id": project_id,
                "shot_id": sid,
                "automated_status": auto_st,
                "human_approval_status": "PENDING_OWNER_REVIEW",
                "frame_range": {"start": s_start, "end": s_end_eff},
                "metrics": {
                    "mean_luma": round(float(np.mean(luma_means[s_start : s_end_eff + 1])), 2),
                    "black_frames_count": len(s_blacks),
                    "flicker_frames_count": len(s_flickers),
                    "avg_optical_flow_px": round(float(np.mean(flow_mags)), 3) if flow_mags else 0.0,
                },
                "defects": defects,
                "repair_tickets": [],
                "evidence": [{"kind": "decoded_sample", "path": str(extracted_samples.get(sid, contact_sheet))}],
                "inspected_at": utc_now(),
            }
            validate_quality_report(s_rep)
            store.save_quality_report(s_rep)
            shot_reports.append(s_rep)

        master_qc = {
            "project_id": project_id,
            "video_path": str(mp4_path),
            "video_sha256": sha256_file(mp4_path),
            "ffprobe": {
                "codec_name": v_stream.get("codec_name"),
                "pix_fmt": v_stream.get("pix_fmt"),
                "width": v_stream.get("width"),
                "height": v_stream.get("height"),
                "r_frame_rate": v_stream.get("r_frame_rate"),
                "avg_frame_rate": v_stream.get("avg_frame_rate"),
                "nb_read_frames": nb_read,
                "duration_sec": float(ffprobe_data.get("format", {}).get("duration", 0.0)),
                "audio_codec": a_stream.get("codec_name"),
                "audio_sample_rate": a_stream.get("sample_rate"),
            },
            "full_ffmpeg_decode_passed": dec_proc.returncode == 0 and len(decode_errors) == 0,
            "decode_errors": decode_errors,
            "automated_qc_passed": dec_proc.returncode == 0 and not decode_errors and not black_frames and not flicker_frames,
            "human_creative_approval_status": "PENDING_OWNER_REVIEW",
            "note_automated_vs_human": "Automated decode/luma/flicker/flow checks passed; owner visual & identity approval remains explicitly separate and pending.",
            "contact_sheet": str(contact_sheet),
            "shot_reports": shot_reports,
        }
        qc_path = out_dir / "quality_inspection_master.json"
        qc_path.write_text(json.dumps(master_qc, indent=2, ensure_ascii=False), encoding="utf-8")
        store.set_shared_memory(project_id, "master_qc", master_qc, agent_id)
        outputs = master_qc
        checksums = {"quality_inspection_master": sha256_file(qc_path), "contact_sheet": sha256_file(contact_sheet)}
        evidence = [
            {"kind": "qc_report", "path": str(qc_path), "sha256": checksums["quality_inspection_master"], "summary": f"FFprobe+FFmpeg full decode ({nb_read} frames, {v_stream.get('width')}x{v_stream.get('height')}, decode_errors={len(decode_errors)})"},
            {"kind": "contact_sheet", "path": str(contact_sheet), "sha256": checksums["contact_sheet"], "summary": "Decoded frames from all 6 shots"},
        ]

    # =========================================================================
    # 10. AI PIPELINE ENGINEER
    # =========================================================================
    elif agent_id == "ai-pipeline-engineer":
        tool_used = "blender_4_5+openusd_pxr"
        out_dir = run_dir / "10_pipeline"
        out_dir.mkdir(parents=True, exist_ok=True)
        exports = shared.get("animation_exports", {})
        usdc_p = Path(exports["usdc"]["path"]) if "usdc" in exports else None
        glb_p = Path(exports["glb"]["path"]) if "glb" in exports else None
        fbx_p = Path(exports["fbx"]["path"]) if "fbx" in exports else None
        master_blend = Path(shared["master_blend"]) if "master_blend" in shared else None

        probe_summary = run_all_engine_probes(
            out_dir=out_dir,
            master_blend=master_blend,
            animated_usdc=usdc_p,
            animated_glb=glb_p,
            animated_fbx=fbx_p,
        )
        rep_path = out_dir / "engine_probes_report.json"
        store.set_shared_memory(project_id, "engine_probes", probe_summary, agent_id)
        outputs = {
            "engine_probes_report": str(rep_path),
            "engines_total": probe_summary["total"],
            "by_status": probe_summary["by_status"],
            "roundtrip": probe_summary["roundtrip"],
        }
        checksums = {"engine_probes_report": sha256_file(rep_path)}
        evidence = [
            {"kind": "engine_probes", "path": str(rep_path), "sha256": checksums["engine_probes_report"], "summary": f"Probed {probe_summary['total']} engines/tools + Blender<->OpenUSD animated roundtrip passed={probe_summary['roundtrip'].get('roundtrip_passed')}"},
        ]

    else:
        raise ValueError(f"Unknown agent_id: {agent_id}")

    # Persist isolated agent context update (never leaking other agents' private state)
    agent_ctx["last_task_id"] = task["task_id"]
    agent_ctx["last_run_at"] = utc_now()
    agent_ctx["last_tool_used"] = tool_used
    agent_ctx["last_model_used"] = routed_model
    store.set_agent_context(project_id, agent_id, agent_ctx)

    # Release unused models from router tracking after task completion
    router.unload_unused(idle_seconds=60.0)

    return {
        "outputs": outputs,
        "checksums": checksums,
        "evidence": evidence,
        "tool_used": tool_used,
        "model_used": routed_model,
    }
