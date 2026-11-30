# PatentVision AI – Phase 2 Performance Optimization Report

**Branch:** `performance-optimization` (branched from `main` at `517c2bf`, leaving `main` unmodified)  
**Benchmark Target:** Project 5 (`dust`, 7 real product photos: Front, Rear, Bottom, Left, Perspective, Right, Top; `u2net` model locally, `u2netp` in Render Docker build)

---

## 1. Key Bottlenecks Found by Profiling

1. **Redundant GrabCut passes after AI/alpha cutouts (`backend/app/ai/segmentation.py`, `backend/app/ai/pipeline.py`):**
   - Baseline profiling revealed that `segmentation` took **3.04–5.34 s per image** (**22.19 s** across the 7 views — **67.3%** of total pipeline time), running both `_grabcut` and `_center_prior_grabcut` on every photo even after `rembg` already produced a clean cutout.
   - Inspecting all 7 images in Project 5 showed `choose_mask()` selected `rembg` 7/7 times (because `rembg`/`prior-alpha` carries a `-0.55`/`-0.65` preference bonus).
2. **Duplicate PNG encoding & redundant storage uploads (`backend/app/ai/pipeline.py`, `backend/app/services/processing.py`, `backend/app/api/images.py`):**
   - Each image previously ran `encode_png()` 23 times (re-encoding `bgr`, `mask_clean`, `overlay_diag`, `smoothed`, `photo_edges`, `clean_internal`, `comb_canvas`, and `drawing.image` multiple times) and uploaded 25 files (5 primary outputs + 20 diagnostics, 11 of which were exact duplicates) plus 6 extra `storage.exists()` checks per image.
3. **Cold-start model latency (`backend/app/main.py`):**
   - `rembg` ONNX session initialization took **16.0 s** on cold start (1.5–1.7 s when cached on disk). Added background-thread warm-up during FastAPI `lifespan` startup.
4. **Frontend status schema mismatch & polling overhead (`frontend/src/lib/types.ts`, `frontend/src/app/projects/[id]/page.tsx`, `frontend/src/app/images/[id]/page.tsx`):**
   - `ProjectProcessStatus` read `st.completed + st.failed` while the backend returned `completed_count` and `failed_count` (`undefined + undefined = NaN`).
   - `usePolling` and image actions re-fetched `getDocumentMetadata` and `listDocuments` alongside project views on every refresh; `images/[id]/page.tsx` re-fetched `/diagnostics` whenever `image.result` object identity changed.
5. **Render / Supabase client & server tuning (`backend/app/core/storage.py`, `backend/Dockerfile`, `Dockerfile`):**
   - Cached the Supabase Storage bucket client in `SupabaseStorage._bucket()`, added missing `log` logger import, and removed redundant duplicate-error fallback on `upsert=true`.
   - Added `--timeout-keep-alive 65` to Uvicorn (exceeding Render's 60 s idle timeout; verified via `uvicorn --help` that `--timeout` is not a valid Uvicorn flag).
   - Added a throttled (>=30 s) DB heartbeat inside `_execute` so long jobs reset `result.updated_at` without per-stage commit overhead.

---

## 2. Before vs. After Benchmark (Project 5, 7 Views, Local)

| Image / Metric | Baseline (`main`) | Optimized (`performance-optimization`) | Speedup |
|---|---:|---:|---:|
| Model warmup (`rembg` session init) | 15.99 s (cold) | 1.50–1.70 s (warmed at startup) | — |
| `Front` view | 5.06 s | 1.75 s | **2.89x** |
| `Rear` view | 4.50 s | 0.99 s | **4.55x** |
| `Bottom` view | 5.22 s | 1.03 s | **5.07x** |
| `Left` view | 6.78 s | 1.10 s | **6.16x** |
| `Perspective` view | 2.47 s | 0.89 s | **2.78x** |
| `Right` view | 5.27 s | 1.21 s | **4.36x** |
| `Top` view | 2.86 s | 1.76 s | **1.63x** |
| **Total wall time (all 7 images)** | **32.98 s** | **9.31 s** *(8.65 s prior run)* | **3.54x – 3.81x faster** |
| Storage uploads per image (remote) | 25 files | 14 files (canonical + aliases in `images.py`) | **-44% uploads** |
| PNG encodings per image | 23 encodes | 13 unique encodes | **-43% PNG encodes** |
| Local peak RSS (`u2net` model) | Not captured (`N/A`) | 1113 MB (`u2net` 176 MB weights) | Measured via Win32 `GetProcessMemoryInfo` |

> **Note on Render 512 MB Free Tier:** Local profiling resolved `PV_REMBG_MODEL=u2net` (`1113 MB` RSS due to the 176 MB `u2net.onnx` model). The Render `Dockerfile` pre-bakes `u2netp` (4.6 MB) with `NUMBA_DISABLE_JIT=1`, `OMP_NUM_THREADS=1`, and `max_concurrent_jobs=1` to fit within 512 MB RAM.

---

## 3. Verification Results

- **Backend test suite (`pytest backend/tests/ -q --tb=short`):** **133 passed** (in 85.44 s)
- **Frontend type-check (`npx tsc --noEmit`):** **0 errors**
- **Frontend test suite (`npx vitest run`):** **7 files, 46/46 tests passed**
- **Frontend production build (`npm run build`):** **Compiled cleanly** (all 5 routes built)
