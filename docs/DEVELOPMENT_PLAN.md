# RAINCAST — Development Plan & Risk Register

## 1. Environment Snapshot (Phase 00)

| Item | Detected Value | Notes |
|---|---|---|
| OS | Windows 11 | PowerShell 5.1 |
| Python | 3.13.17 | Project venv created at `backend/.venv` |
| Node.js | v26.15.0 | Use `npm.cmd` in PowerShell if execution policy blocks `npm.ps1` |
| npm | 12.2.3 | Works cleanly via `npm.cmd` |
| Git | 2.56.1.windows.2 | Ready |
| Docker | Not installed locally | Full `docker-compose.yml` & Dockerfiles included for Docker environments |

## 2. Implementation Phases

| Phase | Scope | Key Deliverables | Verification Gate |
|---|---|---|---|
| **00** | Repo inspection & planning | `ARCHITECTURE.md`, `DEVELOPMENT_PLAN.md`, `DATA_SOURCES.md`, `API_INTEGRATION_PLAN.md` | Runtimes checked, official docs verified |
| **01** | Project foundation | Monorepo, `.env.example`, `.gitignore`, `docker-compose.yml`, `LICENSE`, GitHub Actions CI | Folder structure ready |
| **02** | Database layer | SQLAlchemy models, Alembic migrations, repositories, health checks, seed script | Migration up + CRUD tests pass |
| **03** | Provider adapters | Open-Meteo (forecast/geocoding/archive), IMD adapter (auth-aware), RainViewer radar | Adapter unit tests + real API smoke test |
| **04** | Backend API & live updates | `/api/v1/*` endpoints, Pydantic schemas, TTL cache, rate limiter, APScheduler, SSE stream | FastAPI TestClient suite passes |
| **05** | ML & anomaly pipeline | Dataset ingestion, feature engineering, time-series split, Baseline / RF / XGBoost, Isolation Forest | Leakage tests + real metrics + model card |
| **06** | Frontend foundation & dashboard | React + Vite + Tailwind + Overview + Rainfall + Wind + Sun & UV | `npm.cmd run build` + Vitest tests |
| **07** | Live Map, Storm Tracker, Alerts, News | MapLibre GL JS layers, RainViewer animation, Storm tracker, Alert centre, Bulletin directory | Component & interaction tests |
| **08** | AI Predictions, Analytics, Sources, Settings | Prediction UI, CSV export, Historical comparison, Provider health, Settings + Demo Mode toggle | Full E2E/integration checks |
| **09** | Security & automated testing | Pytest backend + ML tests, Vitest frontend tests, CORS/rate-limit/env audit | All automated tests passing |
| **10** | Documentation & final handoff | `README.md`, `API_DOCUMENTATION.md`, `DATABASE_SCHEMA.md`, `ML_PIPELINE.md`, `SECURITY.md`, `TESTING.md`, `DEPLOYMENT.md`, `TROUBLESHOOTING.md` | Complete Definition of Done check |

## 3. Risk Register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| IMD API requires registration, JWT Bearer token, API key, and static IP whitelisting | High | Medium | Implement complete auth-aware IMD adapter returning `AUTH_REQUIRED` + exact registration checklist; keep Open-Meteo clearly labeled as forecast fallback without substituting for official warnings. |
| RainViewer free tier restricts zoom to `z<=7` and removed nowcast/satellite frames | Certain | Low | Configure MapLibre `maxzoom: 7`, use Universal Blue (`color=2`), show past radar frames only, clearly label time-range limits, and handle empty radar gracefully. |
| Open-Meteo non-commercial limits (600/min, 5,000/hr, 10,000/day) | Low | Medium | Server-side TTL caching (10–30 min), shared DB persistence, configurable scheduler polling, and CC BY 4.0 attribution. |
| Public OSM standard tile server bans heavy app traffic | Medium | Medium | Use configurable `VITE_MAP_STYLE_URL` defaulting to CartoDB Dark Matter GL style with full attribution. |
| Python 3.13 wheel compatibility (e.g., GeoPandas/XGBoost) | Medium | Low | Pin compatible binary wheels; make GeoPandas/XGBoost gracefully optional in backend inference with clear fallback reporting if unavailable. |
| Docker not installed on local Windows machine | Certain | Low | Provide SQLite zero-setup local mode so app runs & tests immediately, plus full Dockerfiles/`docker-compose.yml` for Postgres + TimescaleDB deployment. |
| Free-tier cloud hosting limits change over time | High | Low | Document local Docker deployment as primary and caveat optional cloud hosting tiers with "verify current limits" note. |
