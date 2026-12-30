# RAINCAST — Deployment Guide

## 1. Local Docker Compose (Recommended for PostgreSQL + TimescaleDB)

Prerequisites: Docker Desktop installed and running.

```powershell
cd d:\raincast
Copy-Item .env.example .env
# Edit .env to set a strong POSTGRES_PASSWORD (and optional IMD credentials)
docker compose up --build -d
```

Endpoints once healthy:
- Frontend (Nginx): `http://localhost:8080`
- Backend API: `http://localhost:8000/api/v1`
- Swagger API Docs: `http://localhost:8000/docs`
- PostgreSQL / TimescaleDB: `localhost:5432`

Check health:
```powershell
docker compose ps
docker compose logs -f backend
```

Run migrations manually if needed:
```powershell
docker compose exec backend alembic upgrade head
```

Stop stack:
```powershell
docker compose down
```

## 2. Local Native Windows 11 Development (No Docker Required)

Uses SQLite (`sqlite:///./raincast.db`) automatically for instant local operation — see `README.md` for full step-by-step PowerShell commands.

## 3. Optional Free-Tier Cloud Hosting Caveats

Before deploying publicly to any cloud platform (e.g., Render, Fly.io, Railway, Vercel, Cloudflare Pages, Supabase, Neon):
- **Verify current free-tier limits, sleep/idle policies, outbound IP rules, and commercial terms** — providers frequently revise quotas.
- Remember that **Open-Meteo free tier is strictly non-commercial** and shared cloud outbound IPs may hit rate limits faster.
- Remember that **RainViewer public API is for personal/educational/small community use** (`100 req/min/IP`).
- **IMD API requires static public IP whitelisting**, which serverless/dynamic free tiers generally do not provide.
