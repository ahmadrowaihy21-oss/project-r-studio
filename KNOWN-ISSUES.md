# Known Issues & Honest Limitations — ROW GEN STUDIO | AI Production Team V1.0

1. **Human Creative Approval Pending (`PENDING_OWNER_REVIEW`)**: All automated technical checks (FFprobe, full FFmpeg decode, OpenCV luma/flicker/optical flow, SHA256 asset verification) passed on `ROW-07 — THE ARRIVAL`, but owner creative sign-off on identity fidelity, lighting, and visual styling is deliberately NOT auto-granted.
2. **Shot 04 Close-Up Focus Softness & Hair Shading**: In Shot 04 (`85mm`, `f/2.8`, focus distance `1.15m`), shallow DoF slightly softens ROW-07's face during micro-head turns. Recommended V1.1 fix: increase aperture to `f/5.6` and bind DoF focus object to the `head` bone.
3. **Procedural FK Walk Residual Foot-Slip**: Shot 03 uses a deterministic procedural FK walk cycle with linear root glide and ankle compensation (`max_ground_penetration_m = 0.0`, `min_hand_to_hips_clearance_m = 0.3191m`). True millimeter foot-locking requires IK pinning or consented human mocap FBX data (currently absent).
4. **Canonical Logo Background Plate**: Official `Downloads/ROW GEN/ROW-GEN-STUDIO-Logo.png` is an opaque RGB/RGBA image with a dark rectangular backing plate rather than an alpha-cutout vector PNG; Shot 06 displays it cleanly centered above ROW-07 without overlapping the hero, and a transparent PNG asset is recommended for V1.1.
5. **No Jaw Bone / Phonetic Lip-Sync**: Canonical `ABO7MEED-07.blend` contains 53 bones and 9 facial expression shape keys (`Blink`, `BrowRise.L/R`, `CheekRaise.L/R`, `Focus`, `LipPress`, `Smile.L/R`) with **no jaw bone**; therefore phonetic lip-sync is NOT claimed.
6. **Hardware & Driver Ceilings on Host `AHMAD` (GTX 1660 SUPER 6GB, Driver 555.99, 16GB RAM)**:
   - **FFmpeg 9.1 `h264_nvenc`**: Requires NVENC API 13.1 (driver 610+); host runs driver 555.99 (API 12.2). Resolved by encoding with `libx264` (`CRF 18`, `yuv420p`, `-fps_mode cfr`) with zero decode errors.
   - **Unreal Engine Path Tracer**: Blocked by DXR Tier 1.0 hardware (UE 5.9 Path Tracer requires DXR Tier 1.1). Live Unreal Engine launch was also deferred during active concurrent Codex session to protect host 16GB RAM / 6GB VRAM.
   - **Large Generative Models (FLUX.2 Klein 13GB, TRELLIS 16GB, Wan2.2 24GB)**: Exceed measured 6GB VRAM ceiling (`BLOCKED` by hardware).
7. **Uninstalled / Absent Local Services**:
   - **Ollama / Local LLM & VLM**: Binary not installed and `127.0.0.1:11434` unreachable (`NOT INSTALLED`). Deterministic rule-based planning & OpenCV QC operate honestly without fabricating LLM responses.
   - **ROWAIHY MIND**: No live local service discovered (`NOT INSTALLED`); required REST contract is documented in `ARCHITECTURE.md` and `CODEX-HANDOFF.md`.
   - **MaterialX & Standalone PyOpenColorIO Python Wheels**: Not installed in Python 3.14 venv (Blender bundled AgX/Filmic OCIO handles render color management).
   - **Twinmotion 2026.1 & RealityScan 2.2**: Installed locally but lack non-interactive headless batch CLI / require Epic login & consented photogrammetry capture set.
8. **Windows PowerShell Execution Policy**: Host policy restricts unsigned `.ps1` execution by default; all 5 operational scripts run cleanly via `powershell -ExecutionPolicy Bypass -File .\<script>.ps1` without altering global OS security settings.
