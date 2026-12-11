# MediFind — Phase 3 Walkthrough

## What Was Built

### 1. Intelligent 4-Stage Medicine Search Pipeline
- Implemented [search_service.py](file:///z:/Antigravity/backend/app/services/search_service.py) and rate-limited route [search.py](file:///z:/Antigravity/backend/app/routers/search.py) (`GET /api/v1/search/medicines`, protected by `RATE_LIMIT_SEARCH=60/minute`).
- **Pipeline stages:**
  1. **Normalisation (`normalize_search_query`):** Lowercases, strips punctuation, separates glued letter/digit tokens (`omniclav375` -> `omniclav 375`), and standardizes units (`500 mg` -> `500mg`).
  2. **Fuzzy Matching & Typo Correction (`RapidFuzz`):** Detects out-of-vocabulary query tokens and generates `"Did you mean...?"` corrections (e.g., `"Paracetmol"` -> `"paracetamol"`) across prioritized generics and stocked-universe terms, then scores candidate matches using `WRatio` and `token_set_ratio`.
  3. **Semantic Reranking (`sentence-transformers`):** Encodes query and top-15 fuzzy shortlist texts with `sentence-transformers/all-MiniLM-L6-v2` (with in-memory candidate vector caching and graceful TF-IDF fallback if offline).
  4. **Calibrated Ranking, Location Radius & Sort:** Combines exact/prefix, fuzzy, and semantic scores into `confidence_score` (`0..1`), joins live stock counts, minimum price, and Haversine distance (`nearest_distance_km`), supports `radius_km` filtering and sorting by `relevance`, `distance`, or `price`, and logs queries to `search_logs`.

### 2. Availability Checking with Staleness Separation
- Implemented [availability_service.py](file:///z:/Antigravity/backend/app/services/availability_service.py) and `GET /api/v1/medicines/{medicine_id}/availability` in [medicines.py](file:///z:/Antigravity/backend/app/routers/medicines.py).
- Separates pharmacy listings cleanly into:
  - `confirmed_available` (`quantity > 0` and updated within `STALE_THRESHOLD_HOURS=48`)
  - `stale_unverified` (`quantity > 0` and older than `48` hours)
  - `out_of_stock` (`quantity == 0`)
- Always includes the mandatory safety disclaimer: *"Please consult a doctor or pharmacist before using any alternative."*

### 3. Search Benchmark on `search_logs.csv`
- Implemented [eval_search.py](file:///z:/Antigravity/ml/pipelines/eval_search.py) and recorded benchmark metrics in [search_benchmark.json](file:///z:/Antigravity/ml/reports/search_benchmark.json).
- Evaluated 200 real queries against the 253,821-row catalogue: **95.5% molecule top-1 accuracy**, **97.0% molecule top-5 accuracy**, **86.57% product top-1**, and **94.03% product top-5**.

### 4. Customer Search & Leaflet Map UI
- Added [SearchPage.tsx](file:///z:/Antigravity/frontend/src/pages/SearchPage.tsx) (typo correction `"Did you mean:"` button, city presets + browser GPS, radius selector, sort selector, confidence badges).
- Added [MedicineDetailPage.tsx](file:///z:/Antigravity/frontend/src/pages/MedicineDetailPage.tsx) and [AvailabilityMap.tsx](file:///z:/Antigravity/frontend/src/components/AvailabilityMap.tsx) (interactive Leaflet map with color-coded pharmacy markers + customer radius circle and three separated availability sections).

---

## How to Run Locally

```powershell
# Backend (from z:\Antigravity\backend)
$env:HF_HUB_OFFLINE = "1"
& "$env:LOCALAPPDATA\medifind_venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000

# Frontend (synced to local NTFS for Vite)
$localFe = "$env:LOCALAPPDATA\medifind_frontend"
robocopy z:\Antigravity\frontend $localFe /MIR /XD node_modules dist /NFL /NDL /NJH /NJS | Out-Null
Push-Location $localFe
& "$env:LOCALAPPDATA\Programs\nodejs\npx.cmd" vite --host 127.0.0.1 --port 5173
```

---

## Known Issues
- `chrome_devtools` MCP remains unavailable in this session; live endpoints and React views were verified via `httpx` against running `uvicorn` + `vite` servers and Vitest component tests.
- First-time cold start of `sentence-transformers/all-MiniLM-L6-v2` on CPU takes ~3s; setting `HF_HUB_OFFLINE=1` avoids network checks once cached locally.
