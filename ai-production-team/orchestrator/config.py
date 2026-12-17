"""Central configuration and path isolation for ROW AI Production Orchestrator."""
from __future__ import annotations

import os
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
WORKTREE_ROOT = PACKAGE_ROOT.parent
SCHEMAS_DIR = PACKAGE_ROOT / "schemas"
UI_DIR = PACKAGE_ROOT / "ui"
BLENDER_SCRIPTS_DIR = PACKAGE_ROOT / "blender_scripts"

RUNTIME_DIR = Path(os.environ.get("ROW_AI_RUNTIME_DIR", str(PACKAGE_ROOT / "runtime")))
OUTPUTS_DIR = Path(os.environ.get("ROW_AI_OUTPUTS_DIR", str(PACKAGE_ROOT / "outputs")))
CACHE_DIR = Path(os.environ.get("ROW_AI_CACHE_DIR", str(PACKAGE_ROOT / "cache")))
DB_PATH = RUNTIME_DIR / "orchestrator.sqlite"
PID_FILE = RUNTIME_DIR / "orchestrator.pid"
LOG_FILE = RUNTIME_DIR / "orchestrator.log"

SERVER_HOST = "127.0.0.1"
SERVER_PORT = int(os.environ.get("ROW_AI_PORT", "8820"))

# Existing labs (read-only / API consumers; never stop or overwrite their state)
ROW_MOTION_ROOT = Path(r"C:\Users\ahmad\CODES\ROW_MOTION_STUDIO")
ROW_MOTION_API = "http://127.0.0.1:8808"
ROW_GEN_PRODUCTION_ROOT = Path(
    r"C:\Users\ahmad\OneDrive\Documents\ChatGPT\PROJECT R STUDIO\ROW-GEN-Production"
)
ROW_GEN_PRODUCTION_API = "http://127.0.0.1:8810"
LIQUID_MORPH_ROOT = Path(
    r"C:\Users\ahmad\OneDrive\Documents\ChatGPT\PROJECT R STUDIO\row-liquid-morph-engine"
)
VISUAL_REALISM_ROOT = Path(
    r"C:\Users\ahmad\OneDrive\Documents\ChatGPT\PROJECT R STUDIO\rowaihy-visual-realism-engine"
)
SPORTIX_SKILLS_ROOT = Path(
    r"C:\Users\ahmad\.gemini\config\plugins\migrated-settings\skills"
)

# Shared Windows byte-0 heavy GPU operation lock with ROW MOTION / ROW GEN labs
SHARED_HEAVY_LOCK_PATH = (
    ROW_MOTION_ROOT / "Data" / "heavy-operation.lock"
    if (ROW_MOTION_ROOT / "Data").is_dir()
    else RUNTIME_DIR / "heavy-operation.lock"
)

# Canonical read-only source assets (NEVER edit in place)
CANONICAL_ROW07_BLEND = Path(r"C:\Users\ahmad\Downloads\ROW-Connect-07\ROW-07\ABO7MEED-07.blend")
CANONICAL_ROW07_GLB = Path(r"C:\Users\ahmad\Downloads\ROW-Connect-07\ROW-07\ABO7MEED-07.glb")
CANONICAL_ROW07_BLEND_SHA256 = (
    "c8bd1fcbd4e4f32b00ec98d720cb30a8e321e7b5c3ae215067ad60c6ac28e98c"
)
CANONICAL_LOGO_PNG = Path(r"C:\Users\ahmad\Downloads\ROW GEN\ROW-GEN-STUDIO-Logo.png")
CANONICAL_LOGO_SHA256 = (
    "f3981af7d65cd06007acb7f25aeb15a6354766170cbed403990a43a8542d492a"
)

# Discovered local tool binaries
BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")
UNREAL_EDITOR_EXE = Path(
    r"C:\Users\ahmad\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"
)
UNREAL_CMD_EXE = Path(
    r"C:\Users\ahmad\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
)
TWINMOTION_EXE = Path(
    r"C:\Users\ahmad\Epic Games\Twinmotion2026.1\Twinmotion\Binaries\Win64\Twinmotion.exe"
)
REALITYSCAN_EXE = Path(
    r"C:\Users\ahmad\Epic Games\RealityScan_2.2\RealityScan.exe"
)
FFMPEG_9_EXE = Path(
    r"C:\Users\ahmad\AppData\Local\Microsoft\WinGet\Packages"
    r"\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
    r"\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
)
FFPROBE_9_EXE = FFMPEG_9_EXE.with_name("ffprobe.exe")
FFMPEG_6_EXE = ROW_GEN_PRODUCTION_ROOT / "Integrations" / "FFmpeg-6.1.1" / "bin" / "ffmpeg.exe"
COMFY_PYTHON_EXE = ROW_GEN_PRODUCTION_ROOT / ".venvs" / "comfy" / "Scripts" / "python.exe"
COMFY_ROOT = ROW_GEN_PRODUCTION_ROOT / "Integrations" / "ComfyUI"
STT_PYTHON_EXE = ROW_GEN_PRODUCTION_ROOT / ".venvs" / "stt" / "Scripts" / "python.exe"
WHISPER_BASE_DIR = ROW_GEN_PRODUCTION_ROOT / "Integrations" / "Whisper-base"
SAPI_TTS_PS1 = ROW_GEN_PRODUCTION_ROOT / "Core" / "sapi_tts.ps1"
UE_FIREWALL_PROOF = ROW_GEN_PRODUCTION_ROOT / "Reports" / "firewall-authorized-apply.json"

GIT_EXE = Path(
    r"C:\Users\ahmad\.cache\codex-runtimes\codex-primary-runtime"
    r"\dependencies\native\git\cmd\git.exe"
)
VENV_PYTHON_EXE = WORKTREE_ROOT / ".venv" / "Scripts" / "python.exe"


def ensure_dirs() -> None:
    for d in (RUNTIME_DIR, OUTPUTS_DIR, CACHE_DIR):
        d.mkdir(parents=True, exist_ok=True)
