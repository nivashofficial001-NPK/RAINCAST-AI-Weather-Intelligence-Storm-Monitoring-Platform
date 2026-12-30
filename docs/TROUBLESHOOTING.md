# RAINCAST — Troubleshooting Guide

| Issue | Likely Cause | Fix |
|---|---|---|
| `npm.ps1 cannot be loaded because running scripts is disabled` | Windows PowerShell execution policy | Use `npm.cmd` instead of `npm`, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. |
| IMD shows `AUTH REQUIRED` on Alerts / Storms | IMD portal credentials or IP whitelist not configured | Register at `https://api.imd.gov.in/public/index.php`, whitelist your server IP, set `IMD_ACCESS_MODE`, `IMD_API_TOKEN`, and `IMD_API_KEY` in `backend/.env`. |
| Map shows `"Radar data currently unavailable."` | RainViewer API unreachable or returned empty `radar.past` frames | Check internet connectivity and `GET /api/v1/map/rain-radar`. Note: free tier provides past frames only (`z<=7`). |
| AI Prediction returns `503 No trained model available` | Model artifacts not yet generated | Run `ml/preprocessing/fetch_dataset.py` then `ml/training/train_models.py`. |
| Map base tiles appear blank | Corporate firewall / offline network blocking CartoDB GL style | Set `VITE_MAP_STYLE_URL` in `.env` to a reachable MapLibre style JSON. |
| Frontend cannot reach backend API | Backend not running on port 8000 or CORS mismatch | Verify `http://localhost:8000/api/v1/health` responds and `CORS_ORIGINS` includes `http://localhost:5173`. |
| PostgreSQL connection refused | Docker/Postgres service stopped | Run `docker compose up -d db`, or temporarily switch `DATABASE_URL=sqlite:///./raincast.db` for local dev. |
| Open-Meteo `429` or `UNAVAILABLE` | Rate limit or temporary outage | RAINCAST caches responses and falls back to last stored DB values with `"Data may be outdated."` banner. Wait and retry. |
