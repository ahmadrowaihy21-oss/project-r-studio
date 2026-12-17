# Installation & Operations Guide — ROW GEN STUDIO | AI Production Team V1.0

## Verified Host Environment
- **Host**: `AHMAD` — Windows 11 Home (`10.0.26300`, Build `26300`)
- **CPU**: 12th Gen Intel Core i5-12400F (6 cores / 12 threads)
- **RAM**: 15.79 GiB (`16,557,908 KB`)
- **GPU**: NVIDIA GeForce GTX 1660 SUPER (`6144 MiB` VRAM, Driver `555.99`)
- **Python**: `3.14.7` (isolated worktree `.venv` referencing verified `ROW_MOTION_STUDIO\.venv` packages via `.pth` to preserve disk space)
- **Blender**: `4.5.11 LTS` (`C:\Program Files\Blender Foundation\Blender 4.5\blender.exe`)
- **FFmpeg / FFprobe**: `9.1` (WinGet `Gyan.FFmpeg`)
- **Node.js**: `C:\Program Files\nodejs\node.exe`

## Setup (Isolated Worktree)
```powershell
# Worktree root
cd C:\Users\ahmad\CODES\row-gen-ai-production-team

# Isolated venv (reuses existing site-packages without duplicating gigabytes on C:\)
C:\Python314\python.exe -m venv --without-pip .venv
Set-Content .venv\Lib\site-packages\row-motion-shared.pth "C:\Users\ahmad\CODES\ROW_MOTION_STUDIO\.venv\Lib\site-packages" -Encoding ASCII
```

## Windows PowerShell Operational Scripts
Note: Windows PowerShell execution policy is NOT modified globally. Invoke scripts with `-ExecutionPolicy Bypass`:

| Script | Purpose | Command |
|---|---|---|
| `Start-ROW-Production.ps1` | Starts loopback Control Room (`127.0.0.1:8820`), writes PID file, verifies `/api/health` | `powershell -ExecutionPolicy Bypass -File .\Start-ROW-Production.ps1` |
| `Stop-ROW-Production.ps1` | Stops **ONLY** the owned `orchestrator.server` PID (never touches 8808/8810/Codex) | `powershell -ExecutionPolicy Bypass -File .\Stop-ROW-Production.ps1` |
| `Check-ROW-Health.ps1` | Prints live RAM/VRAM/CPU/Disk/GPU telemetry & probes 8820, 8810, 8808 | `powershell -ExecutionPolicy Bypass -File .\Check-ROW-Health.ps1` |
| `Test-ROW-Production.ps1` | Runs baseline `PROJECT R STUDIO` Node tests + Pytest acceptance suite | `powershell -ExecutionPolicy Bypass -File .\Test-ROW-Production.ps1` |
| `Run-ROW07-Showcase.ps1` | Executes the full 10-agent `ROW-07 — THE ARRIVAL` production pipeline | `powershell -ExecutionPolicy Bypass -File .\Run-ROW07-Showcase.ps1 -StageMode final_review` |

## Safety & Isolation Rules
- Loopback-only binding (`127.0.0.1:8820`).
- Canonical source assets in `Downloads` are opened **read-only** and copied to versioned folders inside `ai-production-team/outputs/`.
- Heavy GPU operations acquire `C:\Users\ahmad\CODES\ROW_MOTION_STUDIO\Data\heavy-operation.lock` (byte-0 `msvcrt`) so concurrent labs never collide.
