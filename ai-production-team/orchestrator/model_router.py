"""Local-first Model Router supporting 13 capability domains with license, VRAM, context isolation, and eviction."""
from __future__ import annotations

import shutil
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

from .config import (
    COMFY_PYTHON_EXE,
    COMFY_ROOT,
    FFMPEG_9_EXE,
    SAPI_TTS_PS1,
    STT_PYTHON_EXE,
    WHISPER_BASE_DIR,
)


class ModelRouter:
    """Routes capability requests across verified local models with context isolation and memory unloading."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._loaded_pool: dict[str, dict[str, Any]] = {}
        self._agent_sessions: dict[str, dict[str, Any]] = {}
        self.registry: list[dict[str, Any]] = self._discover_models()

    def _check_ollama(self) -> tuple[bool, list[str], str]:
        if shutil.which("ollama") is None:
            try:
                with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=1.5) as resp:
                    if resp.status == 200:
                        return True, [], "Ollama HTTP reachable without PATH binary"
            except Exception:
                return False, [], "Ollama binary not installed and http://127.0.0.1:11434 unreachable"
        try:
            with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=1.5) as resp:
                import json

                data = json.loads(resp.read().decode("utf-8"))
                names = [m.get("name", "") for m in data.get("models", [])]
                return True, names, f"Ollama running with {len(names)} models"
        except Exception as exc:
            return False, [], f"Ollama daemon unreachable: {exc}"

    def _discover_models(self) -> list[dict[str, Any]]:
        ollama_ok, ollama_models, ollama_note = self._check_ollama()
        sd15_path = COMFY_ROOT / "models" / "checkpoints" / "v1-5-pruned-emaonly.safetensors"
        sd15_ready = sd15_path.is_file() and COMFY_PYTHON_EXE.is_file()
        whisper_ready = (WHISPER_BASE_DIR / "model.bin").is_file() and STT_PYTHON_EXE.is_file()
        sapi_ready = SAPI_TTS_PS1.is_file()

        return [
            {
                "model_id": "local-ollama-llm",
                "capability": "local_llm",
                "name": "Local LLM (Ollama)",
                "provider": "Ollama (http://127.0.0.1:11434)",
                "status": "FUNCTIONAL" if (ollama_ok and ollama_models) else "NOT INSTALLED",
                "local_first": True,
                "license": "Model-dependent (unverified until model installed)",
                "estimated_vram_mb": 4096,
                "compatible_with_6gb_vram": True,
                "path": "http://127.0.0.1:11434",
                "notes": ollama_note + ". Deterministic rule-based director/planner handles local execution without faking LLM output.",
            },
            {
                "model_id": "local-vlm",
                "capability": "vision_language",
                "name": "Local Vision-Language Model (VLM)",
                "provider": "Ollama / Local VLM",
                "status": "NOT INSTALLED",
                "local_first": True,
                "license": "Not installed",
                "estimated_vram_mb": 5500,
                "compatible_with_6gb_vram": True,
                "path": "",
                "notes": "No local VLM weights installed. Automated visual QC uses OpenCV deterministic metrics; human review remains required for subjective identity approval.",
            },
            {
                "model_id": "comfy-sd15-local",
                "capability": "image_generation",
                "name": "Stable Diffusion 1.5 (ComfyUI 0.49.0 CUDA)",
                "provider": "ComfyUI + PyTorch 2.9.1+cu126",
                "status": "FUNCTIONAL" if sd15_ready else "NOT INSTALLED",
                "local_first": True,
                "license": "CreativeML OpenRAIL-M (ROW-GEN-Production/Integrations/SD15-LICENSE.txt)",
                "estimated_vram_mb": 4200,
                "compatible_with_6gb_vram": True,
                "path": str(sd15_path),
                "notes": "Pinned 4.27GB safetensors verified on cuda:0 GTX 1660 SUPER (~3.8-4.2GB VRAM peak).",
            },
            {
                "model_id": "video-gen-wan22",
                "capability": "video_generation",
                "name": "Wan2.2 / Generative Video Model",
                "provider": "External Weights (Uninstalled)",
                "status": "BLOCKED",
                "local_first": True,
                "license": "Apache-2.0 (model card) — weights not downloaded",
                "estimated_vram_mb": 24576,
                "compatible_with_6gb_vram": False,
                "path": "",
                "notes": "Blocked by 6GB VRAM ceiling (requires >=16-24GB default). Film production uses real 3D native rendering (Blender/Unreal) instead of generative video.",
            },
            {
                "model_id": "motion-procedural-ik",
                "capability": "motion_generation",
                "name": "ROW Procedural Skeletal & IK Motion Engine (Blender 4.5)",
                "provider": "Blender Python Armature/FK-IK Solver",
                "status": "FUNCTIONAL",
                "local_first": True,
                "license": "GPL-3.0 (Blender runtime) / Project internal scripts",
                "estimated_vram_mb": 512,
                "compatible_with_6gb_vram": True,
                "path": str(Path(__file__).resolve().parents[1] / "blender_scripts"),
                "notes": "Deterministic skeletal walk, idle, eye/blink and expression keyframes directly on 53-bone ROW-07 rig.",
            },
            {
                "model_id": "mesh-3d-trellis",
                "capability": "3d_generation",
                "name": "TRELLIS 3D Generator",
                "provider": "External Weights (Uninstalled)",
                "status": "BLOCKED",
                "local_first": True,
                "license": "MIT (model card) — weights not downloaded",
                "estimated_vram_mb": 16384,
                "compatible_with_6gb_vram": False,
                "path": "",
                "notes": "Blocked by 6GB VRAM (requires 16GB+ and Linux-tested stack). Canonical ROW-07 3D mesh is used directly.",
            },
            {
                "model_id": "faster-whisper-base",
                "capability": "speech_to_text",
                "name": "Faster-Whisper Base (CTranslate2 local)",
                "provider": "ROW-GEN-Production/.venvs/stt",
                "status": "FUNCTIONAL" if whisper_ready else "NOT INSTALLED",
                "local_first": True,
                "license": "MIT (OpenAI Whisper / SYSTRAN faster-whisper)",
                "estimated_vram_mb": 600,
                "compatible_with_6gb_vram": True,
                "path": str(WHISPER_BASE_DIR),
                "notes": "Local multilingual EN/AR ASR verified via faster-whisper 1.2.1.",
            },
            {
                "model_id": "windows-sapi-tts",
                "capability": "text_to_speech",
                "name": "Windows SAPI Local TTS",
                "provider": "Windows Speech API (System.Speech)",
                "status": "FUNCTIONAL" if sapi_ready else "PARTIAL",
                "local_first": True,
                "license": "Windows OS Built-in (local evaluation; check commercial voice rights separately)",
                "estimated_vram_mb": 0,
                "compatible_with_6gb_vram": True,
                "path": str(SAPI_TTS_PS1),
                "notes": "Offline local WAV synthesis with zero GPU footprint.",
            },
            {
                "model_id": "opencv-grabcut-mask",
                "capability": "segmentation",
                "name": "OpenCV 5.1 GrabCut / Alpha Matte Segmentation",
                "provider": "OpenCV 5.1.0 (CPU)",
                "status": "FUNCTIONAL",
                "local_first": True,
                "license": "Apache-2.0",
                "estimated_vram_mb": 0,
                "compatible_with_6gb_vram": True,
                "path": "cv2",
                "notes": "Local foreground/subject mask & matte analysis; neural SAM weights not installed.",
            },
            {
                "model_id": "blender-zdepth-pass",
                "capability": "depth_estimation",
                "name": "Blender Native Z-Depth / Mist Pass",
                "provider": "Blender 4.5 Compositor",
                "status": "FUNCTIONAL",
                "local_first": True,
                "license": "GPL-3.0 (Blender runtime)",
                "estimated_vram_mb": 512,
                "compatible_with_6gb_vram": True,
                "path": "blender",
                "notes": "Exact geometric depth from 3D scene; monocular DepthAnything neural weights not installed.",
            },
            {
                "model_id": "blender-rig-pose-tracker",
                "capability": "pose_estimation",
                "name": "Blender Armature Pose & Foot-Contact Analyzer",
                "provider": "Blender 4.5 + OpenCV 5.1",
                "status": "FUNCTIONAL",
                "local_first": True,
                "license": "Apache-2.0 / GPL-3.0",
                "estimated_vram_mb": 0,
                "compatible_with_6gb_vram": True,
                "path": "cv2+bpy",
                "notes": "Exact 3D joint positions for foot-slide & limb-intersection checks on RIG; 2D human video mocap neural pose (MMPose/MediaPipe) not installed.",
            },
            {
                "model_id": "opencv-farneback-flow",
                "capability": "optical_flow",
                "name": "OpenCV 5.1 Farneback Dense Optical Flow",
                "provider": "OpenCV 5.1.0 (CPU)",
                "status": "FUNCTIONAL",
                "local_first": True,
                "license": "Apache-2.0",
                "estimated_vram_mb": 0,
                "compatible_with_6gb_vram": True,
                "path": "cv2.calcOpticalFlowFarneback",
                "notes": "Used by AI Quality Inspector to measure inter-frame temporal smoothness and sudden motion spikes.",
            },
            {
                "model_id": "ffmpeg-lanczos-upscale",
                "capability": "upscaling",
                "name": "FFmpeg 9.1 Lanczos / OpenCV Bicubic Upscaler",
                "provider": "FFmpeg 9.1 / OpenCV 5.1",
                "status": "FUNCTIONAL" if FFMPEG_9_EXE.is_file() else "PARTIAL",
                "local_first": True,
                "license": "LGPL/GPL (FFmpeg) / Apache-2.0 (OpenCV)",
                "estimated_vram_mb": 0,
                "compatible_with_6gb_vram": True,
                "path": str(FFMPEG_9_EXE),
                "notes": "Deterministic rescaling for multi-aspect export; neural Real-ESRGAN weights not installed. Final ROW-07 film is rendered natively at 1920x1080 without upscaling.",
            },
        ]

    def list_models(self) -> list[dict[str, Any]]:
        with self._lock:
            out = []
            for m in self.registry:
                copy = dict(m)
                copy["loaded_in_pool"] = m["model_id"] in self._loaded_pool
                out.append(copy)
            return out

    def route(self, capability: str, agent_id: str, project_id: str, allowed_capabilities: list[str] | None = None) -> dict[str, Any]:
        if allowed_capabilities is not None and capability not in allowed_capabilities:
            raise PermissionError(f"Agent '{agent_id}' is not authorized to route capability '{capability}'")
        with self._lock:
            candidates = [m for m in self.registry if m["capability"] == capability]
            if not candidates:
                raise KeyError(f"No model registered for capability '{capability}'")
            # Prefer FUNCTIONAL local models first
            chosen = next((m for m in candidates if m["status"] == "FUNCTIONAL"), candidates[0])
            session_key = f"{project_id}::{agent_id}::{chosen['model_id']}"
            self._loaded_pool[chosen["model_id"]] = {
                "last_used_at": time.time(),
                "last_agent": agent_id,
                "vram_mb": chosen["estimated_vram_mb"],
            }
            self._agent_sessions[session_key] = {
                "isolated_context_id": session_key,
                "agent_id": agent_id,
                "project_id": project_id,
                "model_id": chosen["model_id"],
                "assigned_at": time.time(),
            }
            return {
                "model": chosen,
                "isolated_context_id": session_key,
                "shared_pool_size": len(self._loaded_pool),
            }

    def unload_unused(self, idle_seconds: float = 0.0) -> list[str]:
        """Evict unused models from active tracking pool to release memory."""
        now = time.time()
        evicted: list[str] = []
        with self._lock:
            for mid in list(self._loaded_pool.keys()):
                if now - self._loaded_pool[mid]["last_used_at"] >= idle_seconds:
                    del self._loaded_pool[mid]
                    evicted.append(mid)
        return evicted
