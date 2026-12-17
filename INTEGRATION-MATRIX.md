# Integration Matrix — ROW GEN STUDIO | AI Production Team V1.0

Verified directly on Windows 11 host `AHMAD` (`i5-12400F`, `16 GB RAM`, `NVIDIA GTX 1660 SUPER 6 GB`, Driver `555.99`).
Allowed status vocabulary: `FUNCTIONAL`, `PARTIAL`, `INSTALLED UNTESTED`, `NOT INSTALLED`, `BLOCKED`, `UNSUPPORTED`.

**Summary (32 Probed Entries)**: `19 FUNCTIONAL`, `5 PARTIAL`, `4 INSTALLED UNTESTED`, `3 NOT INSTALLED`, `1 BLOCKED`, `0 UNSUPPORTED`.

## 1. Production & Render Engines
| Engine / Component | Status | Version / Path | Verified Result / Blocker |
|---|---|---|---|
| **Blender 4.5 LTS** | `FUNCTIONAL` | `4.5.11 LTS` (`C:\Program Files\Blender Foundation\Blender 4.5\blender.exe`) | Full 720-frame 1080p ROW-07 production + character/anim/env/cine/VFX + USD/GLB/FBX/ABC/EXR |
| **Blender EEVEE Next** | `FUNCTIONAL` | `4.5.11` | Native 1920×1080 720-frame render + 640×360 benchmark verified |
| **Blender Cycles (CPU / CUDA / OptiX)** | `FUNCTIONAL` | `4.5.11` | Fixed-scene F0180 verified across CPU (`2.26s`), CUDA (`2.15s`), OptiX (`3.07s` / `2.56s`) |
| **Blender Geometry Nodes** | `FUNCTIONAL` | `4.5.11` | `GeometryNodeSubdivideMesh` evaluated cleanly (`1600` polygons) |
| **Unreal Engine 5.9** | `PARTIAL` | `5.9.0` (`UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe`) | Installed + firewall inbound TCP guard verified + DX11 MRQ proven in sibling lab; Path Tracer blocked by DXR Tier 1.0 |
| **Unreal Movie Render Queue** | `PARTIAL` | `UE 5.9` (`Engine\Plugins\MovieScene\MovieRenderPipeline`) | Plugin verified; DX11 MRQ proven in sibling `ROW-GEN-Production`; live launch deferred while Codex shares 16 GB RAM |
| **Unreal Sequencer** | `PARTIAL` | `UE 5.9` (`Engine\Plugins\MovieScene\SequencerScripting`) | Plugin verified; multi-cut LevelSequence proven in sibling lab |
| **Unreal Niagara** | `INSTALLED UNTESTED` | `UE 5.9` (`Engine\Plugins\FX\Niagara`) | Plugin folder present; no fresh Niagara render run in this worktree |
| **Unreal Control Rig** | `INSTALLED UNTESTED` | `UE 5.9` (`Engine\Plugins\Animation\ControlRig`) | Plugin folder present; ROW-07 Control Rig authoring pending |
| **Unreal MetaHuman** | `INSTALLED UNTESTED` | `UE 5.9` (`Engine\Plugins\MetaHuman`) | Plugin folder present; canonical ROW-07 custom rig used instead |
| **Twinmotion 2026.1 / 2025.2** | `INSTALLED UNTESTED` | `2026.1 HF2` (`Epic Games\Twinmotion2026.1`) | Installed locally; lacks headless batch-render CLI (manual GUI entitlement required) |
| **RealityScan 2.2** | `BLOCKED` | `2.2.0` (`Epic Games\RealityScan_2.2\RealityScan.exe`) | Installed; blocked on interactive Epic account login + consented photogrammetry dataset |

## 2. Asset & Color Exchange Formats
| Standard | Status | Verified Evidence |
|---|---|---|
| **OpenUSD (`pxr`)** | `FUNCTIONAL` | `pxr 0.26.11` opened animated `ROW07_animated_clip.usdc` (`169` meshes, `53` joints, `1` SkelAnimation, `upAxis=Z`, `metersPerUnit=1.0`) + **Blender↔USD roundtrip passed with 0 diffs** |
| **OpenColorIO (OCIO / AgX)** | `PARTIAL` | Blender bundled `config.ocio` (AgX/Filmic) active during renders; standalone `PyOpenColorIO` Python wheel not installed |
| **MaterialX** | `NOT INSTALLED` | Standalone Python `MaterialX` SDK absent; Blender Principled BSDF → UsdPreviewSurface used |
| **OpenEXR** | `FUNCTIONAL` | Exported 16-bit half EXR (`121,181` bytes, valid magic `762f3101`) |
| **Alembic (`.abc`)** | `FUNCTIONAL` | Exported animated Alembic (`33,841,260` bytes, frames 240–242) |
| **Autodesk FBX** | `FUNCTIONAL` | Exported baked animated FBX (`27,064,748` bytes) |
| **glTF / GLB 2.0** | `FUNCTIONAL` | Exported valid binary glTF 2.0 (`36,065,488` bytes, magic `glTF`) |

## 3. Runtimes, AI Stack & Sibling Ecosystem Labs
| Runtime / Lab | Status | Version / Evidence |
|---|---|---|
| **Python** | `FUNCTIONAL` | `3.14.7` (isolated worktree `.venv`) |
| **FFmpeg / FFprobe** | `FUNCTIONAL` | `9.1` full build (`libx264` + `aac` verified, `0` decode errors on 720-frame 1080p MP4; `-fps_mode cfr`) |
| **OpenCV** | `FUNCTIONAL` | `5.1.0` (frame audit, black/flicker detection, Farneback dense optical flow) |
| **PyTorch** | `FUNCTIONAL` | `2.9.1+cu126` (`ROW-GEN-Production\.venvs\comfy`) |
| **NVIDIA CUDA** | `FUNCTIONAL` | Active on `cuda:0` (`NVIDIA GeForce GTX 1660 SUPER`, 6144 MiB) |
| **NVIDIA OptiX** | `FUNCTIONAL` | Verified in Blender Cycles OptiX render (`2.56s–3.07s`) |
| **ComfyUI** | `FUNCTIONAL` | `0.49.0` + pinned SD 1.5 (`4.27 GB`, CreativeML OpenRAIL-M) verified on `cuda:0` |
| **Ollama** | `NOT INSTALLED` | Binary absent and `127.0.0.1:11434` unreachable |
| **ROW MOTION Studio API** | `FUNCTIONAL` | Live on `http://127.0.0.1:8808/api/health` (untouched; shared GPU lock coordinated) |
| **ROW Render Lab (`ROW-GEN-Production`)** | `FUNCTIONAL` | Live on `http://127.0.0.1:8810/api/health` (untouched) |
| **ROWAIHY Liquid Morph Engine** | `PARTIAL` | Independent sibling repo (`row-liquid-morph-engine`, `package.json` v1.0.0) |
| **ROWAIHY MIND** | `NOT INSTALLED` | No live local endpoint discovered; REST contract documented in `ARCHITECTURE.md` |

## 4. Cross-Tool Animated Asset Roundtrip Evidence
- **Pipeline**: `Blender 4.5 -> OpenUSD (pxr 0.26.11) -> Blender 4.5 Re-import`
- **Source**: `ROW07_animated_clip.usdc` (SHA256 `2d4437b62c737f7fe8d44f97e68a348c98729031ad8487c33ff73822456b8283`)
- **Comparison Before vs After Re-open**:
  - Scale & Axes: `upAxis=Z`, `metersPerUnit=1.0`, `fps=24.0`
  - Meshes: `169` → `169` (exact match)
  - Skeleton Joints / Bones: `53` → `53` (exact match)
  - Materials: `27` → `27` (exact match)
  - Animation Frame Range: `[240.0, 264.0]` → `[240.0, 264.0]` (exact match)
  - Documented Differences: `None (0)` — `roundtrip_passed = true`
  - Manual Steps Note: Live Blender→Unreal GUI USD import was deferred while Codex shares 16 GB RAM; Unreal USD Z/animation parity remains `PARTIAL`.
