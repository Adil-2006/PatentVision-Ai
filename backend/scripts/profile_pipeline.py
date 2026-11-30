#!/usr/bin/env python3
"""
Profile the PatentVision AI pipeline stage-by-stage.

Usage (from repo root, with venv active):
    python backend/scripts/profile_pipeline.py --project 5

Each stage is timed individually.  Peak RSS is sampled before and after.
Results are printed as a Markdown table and optionally saved to docs/performance_baseline.md.
"""
import argparse
import os
import sys
import time
from pathlib import Path

# ---------------------------------------------------------------------------
# Path bootstrap – allow running from either the repo root or backend/
# ---------------------------------------------------------------------------
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_BACKEND = _REPO_ROOT / "backend"
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

# Ensure relative sqlite/storage paths in .env resolve against backend/
os.chdir(_BACKEND)
os.environ.setdefault("PV_ENV_FILE", str(_BACKEND / ".env"))


def _rss_mb() -> float:
    try:
        import psutil

        return psutil.Process().memory_info().rss / 1024 / 1024
    except ImportError:
        pass
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            counters = _PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(counters)
            k32 = ctypes.windll.kernel32
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            fn = getattr(k32, "K32GetProcessMemoryInfo", None) or ctypes.windll.psapi.GetProcessMemoryInfo
            fn.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESS_MEMORY_COUNTERS), wintypes.DWORD]
            fn.restype = wintypes.BOOL
            handle = k32.GetCurrentProcess()
            if fn(handle, ctypes.byref(counters), counters.cb):
                return counters.WorkingSetSize / 1024 / 1024
        except Exception:
            pass
    try:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        # macOS returns bytes, Linux returns kilobytes
        return usage / (1024 * 1024) if sys.platform == "darwin" else usage / 1024
    except Exception:
        return -1.0


def _fmt(secs: float) -> str:
    if secs < 0:
        return "N/A"
    return f"{secs:.2f} s"


def _fmt_mb(mb: float) -> str:
    if mb < 0:
        return "N/A"
    return f"{mb:.0f} MB"


def profile_project(project_id: int, save_report: bool = False) -> None:
    from app.core import database
    from app.core.config import get_settings
    from app.core.storage import storage
    from app.models import Image
    from sqlalchemy import select

    settings = get_settings()
    database.init_db()

    with database.SessionLocal() as db:
        images = db.scalars(
            select(Image)
            .where(Image.project_id == project_id, Image.is_active == True)
            .order_by(Image.id)
        ).all()

    if not images:
        print(f"No active images found for project {project_id}")
        return

    print(f"\nPatentVision AI – Pipeline Profiler  (project {project_id})\n")
    print(f"{'Image':<30} {'Stage':<28} {'Time':>8}  {'RAM Before':>12}  {'RAM After':>12}")
    print("-" * 100)

    rows: list[dict] = []

    # Warm up the model session before timing (simulate warmed-up server)
    print("Warming rembg/U2Net model session …", end=" ", flush=True)
    t0 = time.perf_counter()
    from app.ai.background import _shared_u2net_session
    _shared_u2net_session()
    warmup_secs = time.perf_counter() - t0
    print(f"done in {warmup_secs:.1f} s")

    rows.append({
        "image": "(model warmup)",
        "stage": "rembg session init",
        "time": warmup_secs,
        "ram_before": -1,
        "ram_after": _rss_mb(),
    })

    from app.ai.background import get_background_remover
    from app.ai.segmentation import get_segmenter
    from app.ai.imaging import load_image
    from app.ai.pipeline import run_pipeline

    remover = get_background_remover(settings.background_remover)
    segmenter = get_segmenter(settings.segmenter, settings.sam_checkpoint, settings.sam_model_type)

    total_start = time.perf_counter()

    for img in images:
        label = f"img {img.id} ({img.view_type or 'unknown'})"

        # --- Stage: storage.read_bytes ---
        stage_times: dict[str, float] = {}

        ram_before = _rss_mb()
        t = time.perf_counter()
        raw = storage.read_bytes(img.storage_key)
        stage_times["storage.read_bytes"] = time.perf_counter() - t
        ram_after_read = _rss_mb()

        # --- Stage: load_image ---
        t = time.perf_counter()
        loaded = load_image(raw, settings.processing_max_side)
        stage_times["load_image"] = time.perf_counter() - t

        # --- Full pipeline (all stages) ---
        pipeline_stages: dict[str, float] = {}
        _last_stage = [None]
        _last_time = [time.perf_counter()]

        def _on_stage(name: str) -> None:
            now = time.perf_counter()
            if _last_stage[0]:
                pipeline_stages[_last_stage[0]] = now - _last_time[0]
            _last_stage[0] = name
            _last_time[0] = now

        ram_before_pipeline = _rss_mb()
        t_pipeline = time.perf_counter()
        try:
            out = run_pipeline(
                raw,
                settings,
                on_stage=_on_stage,
                remover=remover,
                segmenter=segmenter,
                view_type=img.view_type,
            )
            if _last_stage[0]:
                pipeline_stages[_last_stage[0]] = time.perf_counter() - _last_time[0]
            pipeline_ok = True
        except Exception as exc:
            pipeline_ok = False
            pipeline_stages["FAILED"] = time.perf_counter() - t_pipeline
            print(f"  [{label}] Pipeline failed: {exc}")

        ram_after_pipeline = _rss_mb()
        total_pipeline = time.perf_counter() - t_pipeline

        # Print stage rows
        for stage, dt in {**stage_times, **pipeline_stages}.items():
            row = {
                "image": label,
                "stage": stage,
                "time": dt,
                "ram_before": ram_before if stage == "storage.read_bytes" else -1,
                "ram_after": ram_after_pipeline if stage == list(pipeline_stages)[-1] else -1,
            }
            rows.append(row)
            print(
                f"{label:<30} {stage:<28} {_fmt(dt):>8}  "
                f"{_fmt_mb(row['ram_before']):>12}  {_fmt_mb(row['ram_after']):>12}"
            )

        print(
            f"{'':30} {'>>> TOTAL IMAGE':28} {_fmt(total_pipeline):>8}  "
            f"{_fmt_mb(ram_before_pipeline):>12}  {_fmt_mb(ram_after_pipeline):>12}"
        )
        print()

    total_elapsed = time.perf_counter() - total_start
    print(f"\nTotal wall time for {len(images)} images: {_fmt(total_elapsed)}")
    print(f"Peak RAM: {_fmt_mb(_rss_mb())}")

    if save_report:
        report_path = _REPO_ROOT / "docs" / "performance_baseline.md"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            "# PatentVision AI – Performance Baseline\n\n",
            f"Project: {project_id}  |  Images: {len(images)}  |  "
            f"Total time: {_fmt(total_elapsed)}  |  Peak RAM: {_fmt_mb(_rss_mb())}\n\n",
            "| Image | Stage | Time | RAM Before | RAM After |\n",
            "|-------|-------|------:|-----------:|-----------:|\n",
        ]
        for r in rows:
            lines.append(
                f"| {r['image']} | {r['stage']} | {_fmt(r['time'])} "
                f"| {_fmt_mb(r['ram_before'])} | {_fmt_mb(r['ram_after'])} |\n"
            )
        lines.append(f"\n**Total:** {_fmt(total_elapsed)}\n")
        report_path.write_text("".join(lines), encoding="utf-8")
        print(f"\nReport saved to: {report_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Profile PatentVision pipeline per stage")
    parser.add_argument("--project", type=int, default=5, help="Project ID to profile")
    parser.add_argument("--save", action="store_true", help="Save report to docs/performance_baseline.md")
    args = parser.parse_args()
    profile_project(args.project, save_report=args.save)
