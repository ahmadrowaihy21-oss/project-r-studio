"""Resource monitoring, ECO/BALANCED/PERFORMANCE/CINEMATIC/AUTO profiles, and shared GPU lock."""
from __future__ import annotations

import contextlib
import ctypes
import msvcrt
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .config import SHARED_HEAVY_LOCK_PATH, WORKTREE_ROOT

RESOURCE_PROFILES: dict[str, dict[str, Any]] = {
    "ECO": {
        "name": "ECO",
        "description_en": "Low-footprint draft & preview mode for constrained RAM/VRAM or concurrent Codex work.",
        "description_ar": "وضع موفّر للموارد للمعاينات الأولية أثناء عمل Codex أو انخفاض الذاكرة.",
        "max_concurrent_light": 1,
        "max_concurrent_heavy": 1,
        "render_scale": 0.333,
        "preview_width": 640,
        "preview_height": 360,
        "eevee_samples": 4,
        "cycles_samples": 8,
        "texture_limit": 512,
        "use_proxies": True,
        "min_free_ram_mb": 700,
        "min_free_vram_mb": 1024,
        "min_free_disk_gb": 5.0,
        "max_gpu_temp_c": 82,
    },
    "BALANCED": {
        "name": "BALANCED",
        "description_en": "Recommended default for i5-12400F + 16GB RAM + GTX 1660 SUPER 6GB.",
        "description_ar": "الوضع المتوازن الموصى به لعتاد الجهاز الحالي مع حماية أعمال المعمل الأخرى.",
        "max_concurrent_light": 2,
        "max_concurrent_heavy": 1,
        "render_scale": 1.0,
        "preview_width": 960,
        "preview_height": 540,
        "eevee_samples": 8,
        "cycles_samples": 16,
        "texture_limit": 1024,
        "use_proxies": False,
        "min_free_ram_mb": 900,
        "min_free_vram_mb": 1536,
        "min_free_disk_gb": 8.0,
        "max_gpu_temp_c": 84,
    },
    "PERFORMANCE": {
        "name": "PERFORMANCE",
        "description_en": "Higher throughput for batch frames while respecting sequential heavy GPU locking.",
        "description_ar": "وضع الأداء السريع لتسريع الدُفعات مع احترام قفل GPU المتتابع.",
        "max_concurrent_light": 3,
        "max_concurrent_heavy": 1,
        "render_scale": 1.0,
        "preview_width": 1280,
        "preview_height": 720,
        "eevee_samples": 12,
        "cycles_samples": 24,
        "texture_limit": 2048,
        "use_proxies": False,
        "min_free_ram_mb": 1400,
        "min_free_vram_mb": 2048,
        "min_free_disk_gb": 10.0,
        "max_gpu_temp_c": 85,
    },
    "CINEMATIC": {
        "name": "CINEMATIC",
        "description_en": "Final review quality at native 1920x1080 24fps with full detail and adaptive sampling.",
        "description_ar": "وضع الجودة السينمائية لنسخة المراجعة النهائية بدقة 1920×1080 ومعدل 24 إطارًا/ث.",
        "max_concurrent_light": 1,
        "max_concurrent_heavy": 1,
        "render_scale": 1.0,
        "preview_width": 1920,
        "preview_height": 1080,
        "eevee_samples": 16,
        "cycles_samples": 32,
        "texture_limit": 2048,
        "use_proxies": False,
        "min_free_ram_mb": 1000,
        "min_free_vram_mb": 1800,
        "min_free_disk_gb": 10.0,
        "max_gpu_temp_c": 85,
    },
    "AUTO": {
        "name": "AUTO",
        "description_en": "Dynamically selects ECO/BALANCED/PERFORMANCE/CINEMATIC based on live RAM, VRAM, CPU, disk, and GPU temperature.",
        "description_ar": "اختيار تلقائي للميزانية بحسب القياس الحي للذاكرة وVRAM والمعالج والقرص والحرارة.",
        "dynamic": True,
    },
}


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class ResourceManager:
    def __init__(self, lock_path: Path | None = None) -> None:
        self.lock_path = lock_path or SHARED_HEAVY_LOCK_PATH
        self.active_mode = "AUTO"
        self._cpu_prev: tuple[int, int] | None = None
        self._test_budget_override: dict[str, Any] | None = None
        self.peak_stats: dict[str, float] = {
            "peak_ram_load_pct": 0.0,
            "peak_vram_used_mb": 0.0,
            "peak_gpu_util_pct": 0.0,
            "peak_gpu_temp_c": 0.0,
        }

    def set_mode(self, mode: str) -> dict[str, Any]:
        mode_up = mode.upper()
        if mode_up not in RESOURCE_PROFILES:
            raise ValueError(f"Unsupported resource mode: {mode}")
        self.active_mode = mode_up
        return self.effective_profile()

    def set_test_budget_override(self, override: dict[str, Any] | None) -> None:
        """Safe low-budget test override for resource pressure tests without starving OS."""
        self._test_budget_override = override

    def snapshot(self) -> dict[str, Any]:
        mem = _MemoryStatusEx()
        mem.dwLength = ctypes.sizeof(mem)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))

        disk = shutil.disk_usage(WORKTREE_ROOT)

        cpu_pct: float | None = None
        idle, kernel, user = ctypes.c_ulonglong(), ctypes.c_ulonglong(), ctypes.c_ulonglong()
        if ctypes.windll.kernel32.GetSystemTimes(
            ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)
        ):
            cur = (idle.value, kernel.value + user.value)
            if self._cpu_prev and cur[1] > self._cpu_prev[1]:
                delta_total = cur[1] - self._cpu_prev[1]
                delta_idle = cur[0] - self._cpu_prev[0]
                cpu_pct = round(100.0 * (1.0 - delta_idle / delta_total), 1)
            self._cpu_prev = cur

        gpu_info: dict[str, Any] = {
            "available": False,
            "name": None,
            "vram_total_mb": None,
            "vram_used_mb": None,
            "vram_free_mb": None,
            "utilization_pct": None,
            "temperature_c": None,
            "driver_version": None,
        }
        try:
            proc = subprocess.run(
                [
                    "nvidia-smi",
                    "--query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu,driver_version",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                text=True,
                timeout=3,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                parts = [p.strip() for p in proc.stdout.strip().splitlines()[0].split(",")]
                if len(parts) >= 7:
                    gpu_info = {
                        "available": True,
                        "name": parts[0],
                        "vram_total_mb": float(parts[1]),
                        "vram_used_mb": float(parts[2]),
                        "vram_free_mb": float(parts[3]),
                        "utilization_pct": float(parts[4]),
                        "temperature_c": float(parts[5]),
                        "driver_version": parts[6],
                    }
        except (OSError, subprocess.TimeoutExpired, ValueError):
            pass

        ram_total_mb = round(mem.ullTotalPhys / (1024 * 1024), 1)
        ram_free_mb = round(mem.ullAvailPhys / (1024 * 1024), 1)
        disk_free_gb = round(disk.free / (1024 ** 3), 2)
        disk_total_gb = round(disk.total / (1024 ** 3), 2)

        self.peak_stats["peak_ram_load_pct"] = max(self.peak_stats["peak_ram_load_pct"], float(mem.dwMemoryLoad))
        if gpu_info["vram_used_mb"] is not None:
            self.peak_stats["peak_vram_used_mb"] = max(self.peak_stats["peak_vram_used_mb"], gpu_info["vram_used_mb"])
        if gpu_info["utilization_pct"] is not None:
            self.peak_stats["peak_gpu_util_pct"] = max(self.peak_stats["peak_gpu_util_pct"], gpu_info["utilization_pct"])
        if gpu_info["temperature_c"] is not None:
            self.peak_stats["peak_gpu_temp_c"] = max(self.peak_stats["peak_gpu_temp_c"], gpu_info["temperature_c"])

        snap = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "ram_total_mb": ram_total_mb,
            "ram_free_mb": ram_free_mb,
            "ram_load_pct": int(mem.dwMemoryLoad),
            "commit_free_mb": round(mem.ullAvailPageFile / (1024 * 1024), 1),
            "disk_free_gb": disk_free_gb,
            "disk_total_gb": disk_total_gb,
            "cpu_utilization_pct": cpu_pct,
            "gpu": gpu_info,
            "active_mode": self.active_mode,
            "heavy_lock_path": str(self.lock_path),
            "peak_stats": dict(self.peak_stats),
            "test_budget_override": self._test_budget_override,
        }
        return snap

    def effective_profile(self, snap: dict[str, Any] | None = None) -> dict[str, Any]:
        snap = snap or self.snapshot()
        if self.active_mode != "AUTO":
            prof = dict(RESOURCE_PROFILES[self.active_mode])
            prof["selected_by"] = "manual"
            return prof
        ram_free = snap["ram_free_mb"]
        vram_free = snap["gpu"].get("vram_free_mb") or 0
        temp = snap["gpu"].get("temperature_c") or 0
        if ram_free < 1200 or vram_free < 1800 or temp >= 80:
            chosen = "ECO"
        elif ram_free < 3000 or vram_free < 3000:
            chosen = "BALANCED"
        else:
            chosen = "PERFORMANCE"
        prof = dict(RESOURCE_PROFILES[chosen])
        prof["selected_by"] = "auto"
        return prof

    def can_schedule(self, resource_class: str = "light") -> tuple[bool, str, dict[str, Any]]:
        snap = self.snapshot()
        prof = self.effective_profile(snap)
        if self._test_budget_override:
            ov = self._test_budget_override
            if ov.get("max_ram_load_pct") is not None and snap["ram_load_pct"] > ov["max_ram_load_pct"]:
                return False, f"Deferred by low-budget gate: RAM load {snap['ram_load_pct']}% > budget {ov['max_ram_load_pct']}%", snap
            if ov.get("min_free_ram_mb") is not None and snap["ram_free_mb"] < ov["min_free_ram_mb"]:
                return False, f"Deferred by low-budget gate: free RAM {snap['ram_free_mb']}MB < required {ov['min_free_ram_mb']}MB", snap
            if ov.get("min_free_vram_mb") is not None and (snap["gpu"].get("vram_free_mb") or 0) < ov["min_free_vram_mb"]:
                return False, f"Deferred by low-budget gate: free VRAM {snap['gpu'].get('vram_free_mb')}MB < required {ov['min_free_vram_mb']}MB", snap

        if snap["disk_free_gb"] < prof.get("min_free_disk_gb", 5.0):
            return False, f"Low disk space: {snap['disk_free_gb']}GB free", snap
        if resource_class == "heavy_gpu":
            if snap["ram_free_mb"] < prof.get("min_free_ram_mb", 700):
                return False, f"Low free RAM for heavy GPU task: {snap['ram_free_mb']}MB", snap
            gpu = snap["gpu"]
            if gpu.get("available"):
                if (gpu.get("vram_free_mb") or 0) < prof.get("min_free_vram_mb", 1024):
                    return False, f"Low free VRAM: {gpu.get('vram_free_mb')}MB", snap
                if (gpu.get("temperature_c") or 0) >= prof.get("max_gpu_temp_c", 85):
                    return False, f"GPU thermal guard triggered: {gpu.get('temperature_c')}C", snap
        return True, "ok", snap

    @contextlib.contextmanager
    def acquire_heavy_gpu_lock(self, wait_seconds: float = 30.0) -> Iterator[None]:
        """Acquire shared byte-0 msvcrt lock compatible with ROW_MOTION_STUDIO & ROW-GEN-Production."""
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        fh = self.lock_path.open("a+b")
        fh.seek(0, 2)
        if fh.tell() == 0:
            fh.write(b"0")
            fh.flush()
        fh.seek(0)
        start = time.monotonic()
        locked = False
        try:
            while True:
                try:
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                    locked = True
                    break
                except OSError:
                    if time.monotonic() - start >= wait_seconds:
                        raise BlockingIOError(
                            f"Heavy GPU lock busy at {self.lock_path} after {wait_seconds}s"
                        )
                    fh.seek(0)
                    time.sleep(0.5)
            yield
        finally:
            if locked:
                fh.seek(0)
                try:
                    msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
            fh.close()
