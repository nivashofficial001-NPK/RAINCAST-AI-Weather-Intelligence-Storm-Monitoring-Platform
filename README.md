<div align="center">

<img src="frontend/public/icon.svg" alt="RAINCAST Logo" width="88" height="88" />

<h1>RAINCAST</h1>

<p><strong>AI Weather Intelligence &amp; Storm Monitoring Platform</strong></p>
<p>India-focused meteorological monitoring platform with real API integrations, MapLibre GL JS radar maps, official storm tracking, CPU-compatible ML rainfall forecasting, anomaly detection, and historical analytics.</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/TypeScript-5.7-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React" />
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Vite-6-646CFF?style=for-the-badge&logo=vite&logoColor=white" alt="Vite" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-3.4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white" alt="Tailwind CSS" />
</p>

<p>
  <img src="https://img.shields.io/badge/PostgreSQL-TimescaleDB-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/SQLite-Local_Dev-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite" />
  <img src="https://img.shields.io/badge/scikit--learn-ML-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white" alt="scikit-learn" />
  <img src="https://img.shields.io/badge/XGBoost-Regressor-EB5A28?style=for-the-badge&logo=python&logoColor=white" alt="XGBoost" />
  <img src="https://img.shields.io/badge/MapLibre_GL-Radar_Maps-396CB2?style=for-the-badge&logo=maplibre&logoColor=white" alt="MapLibre GL" />
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
</p>

<p>
  <img src="https://img.shields.io/badge/Pandas-150458?style=flat-square&logo=pandas&logoColor=white" alt="Pandas" />
  <img src="https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white" alt="NumPy" />
  <img src="https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white" alt="SQLAlchemy" />
  <img src="https://img.shields.io/badge/HTML5-E34F26?style=flat-square&logo=html5&logoColor=white" alt="HTML5" />
  <img src="https://img.shields.io/badge/CSS3-1572B6?style=flat-square&logo=css3&logoColor=white" alt="CSS3" />
  <img src="https://img.shields.io/badge/GitHub_Actions-CI-2088FF?style=flat-square&logo=githubactions&logoColor=white" alt="GitHub Actions" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="MIT License" />
</p>

</div>

---

<div align="center">

## 📸 Screenshots

<h3>Overview Dashboard — Chennai Live Weather</h3>
<img src="docs/screenshots/overview.png" alt="RAINCAST Overview Dashboard" width="90%" />

<br /><br />

<h3>Interactive Live Weather Map &amp; RainViewer Radar</h3>
<img src="docs/screenshots/live-map.jpg" alt="RAINCAST Interactive Live Map and Radar" width="90%" />

<br /><br />

<h3>Sun &amp; UV Monitoring</h3>
<img src="docs/screenshots/sun-uv.png" alt="RAINCAST Sun and UV Monitoring" width="90%" />

</div>

---

> **Disclaimer**: RAINCAST is an **informational monitoring platform**, not an emergency warning authority. Always consult official agencies (**IMD**, **NDMA Sachet**, **INCOIS**, and **SDMA**) for safety decisions.

---

## Core Product Principle: Strict Data Separation

Every metric, chart, API payload, and badge in RAINCAST separates four fundamentally different data types:

| Badge | Enum | Meaning |
|---|---|---|
| **OBSERVATION** | `OBSERVATION` | Measured or reported by a physical station/agency (e.g., IMD `current_wx`). |
| **FORECAST** | `FORECAST` | Model-estimated current conditions or forecast (e.g., Open-Meteo NWP). |
| **AI PREDICTION** | `AI_PREDICTION` | Generated locally by RAINCAST's trained scikit-learn / XGBoost models (*"Experimental AI rainfall prediction — not an official forecast."*). |
| **OFFICIAL WARNING** | `OFFICIAL_WARNING` | Published by an authorized agency (IMD Green / Yellow / Orange / Red codes only). |

RAINCAST **never** fabricates live alerts, fictional cyclone tracks, synthetic uncertainty cones, or fake "LIVE" badges.

---

## Features (12 Modules)

1. **Overview Dashboard** — Current conditions (Chennai default), feels-like, min/max, rainfall, wind, gusts, humidity, pressure, cloud cover, UV, solar radiation, visibility, sunrise/sunset, charts, active warnings, radar preview.
2. **Interactive Live Map (MapLibre GL JS)** — Click any coordinate for a live weather popup, India-wide view, geolocation, fullscreen, switchable layers, **RainViewer animated past radar** (`z ≤ 7`, Universal Blue), timeline scrubber, opacity & speed controls.
3. **Rainfall Monitor** — Consistent `mm` units, hourly & 7-day forecast charts, probability line chart, strict forecast vs rain-gauge separation.
4. **Wind Monitor** — Speed, gusts, SVG compass rose, explicit meteorological **`FROM`** convention documentation, multi-city stored Indian wind snapshots.
5. **Sun & UV Monitor** — Sunrise, sunset, daylight duration, UV index & educational scale, shortwave solar radiation, `"Unavailable"` when missing.
6. **Storm & Cyclone Tracker** — Observed track (solid), official forecast track (dashed), uncertainty cone **only when published by IMD**, timeline slider, honest empty state.
7. **Official Weather Alert Centre** — IMD Green/Yellow/Orange/Red warnings with state/district/severity/status filters and optional browser notification permission.
8. **Weather News & Bulletins** — Verified official IMD / RSMC / RMC Chennai / NDMA Sachet / INCOIS portal directory (strictly separated from official warnings).
9. **AI Rainfall Prediction & Anomaly Detection** — Chronologically split Baseline Persistence, Random Forest, and XGBoost models with real test metrics (MAE, RMSE, R², wet-day MAE, rain F1) + Isolation Forest / rolling z-score data anomaly detection.
10. **Historical Weather Analytics** — Date-range selector, Indian meteorological seasonal summary, monthly rainfall totals, temperature trends, missing-data counts, CSV export.
11. **Data Sources & Provider Health** — Live status (`CONNECTED`, `DELAYED`, `AUTH_REQUIRED`, `UNAVAILABLE`), licenses, attributions, last success/failure timestamps, and IMD setup checklist.
12. **Settings** — Default Indian city, backend polling interval visibility, and explicit Demo Mode toggle (off by default).

---

## Architecture

```mermaid
flowchart LR
    OM["Open-Meteo API<br/>(CC BY 4.0)"] --> BE["FastAPI Backend<br/>/api/v1 + SSE"]
    IMD["IMD Official API<br/>(Auth-Aware Adapter)"] --> BE
    RV["RainViewer Radar<br/>(Past Frames, z<=7)"] --> BE
    BE --> DB[("PostgreSQL / TimescaleDB<br/>or SQLite Local Dev")]
    BE --> ML["Local ML Engine<br/>(Baseline, RF, XGBoost,<br/>Isolation Forest)"]
    BE --> FE["React + TypeScript + Vite<br/>MapLibre + Recharts PWA"]
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for full details.

---

## Technology Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, MapLibre GL JS, Recharts, TanStack Query, Zustand, Lucide Icons, Vitest, React Testing Library
- **Backend**: Python 3.11–3.13, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, HTTPX, APScheduler, Ruff, Pytest
- **Database**: PostgreSQL + TimescaleDB (Docker Compose); SQLite automatic local dev/test fallback
- **ML**: Pandas, NumPy, Scikit-learn, XGBoost, Joblib
- **Infrastructure**: Docker, Docker Compose, GitHub Actions CI

---

## API Providers & Free Resource Policy

| Provider | Role | Access / Cost | Attribution |
|---|---|---|---|
| [Open-Meteo](https://open-meteo.com/) | Forecasts, geocoding, ERA5 archive | Free keyless non-commercial tier (600/min, 5k/hr, 10k/day) | `Weather data by Open-Meteo.com (CC BY 4.0)` |
| [IMD API](https://api.imd.gov.in/public/) | Official observations, warnings, cyclones | Free govt portal; requires registration, JWT Bearer token, API key, static IP whitelist | `India Meteorological Department (IMD)` |
| [RainViewer](https://www.rainviewer.com/api.html) | Past precipitation radar tiles | Free personal/educational API (`radar.past` only, `z ≤ 7`, Universal Blue, 100 req/min/IP) | `Weather data by RainViewer` |
| [CARTO / OSM](https://operations.osmfoundation.org/policies/tiles/) | Configurable MapLibre base map | Free dark-matter GL style (does not abuse OSM standard tiles) | `© OpenStreetMap contributors © CARTO` |

No paid AI APIs, paid SMS/WhatsApp services, or paid map subscriptions are required.

---

## Quick Start — Windows 11 PowerShell (Beginner-Friendly)

> **PowerShell Note**: If `npm` is blocked by execution policy, use **`npm.cmd`** (shown below).

### 1. Copy Environment File
```powershell
cd d:\raincast
Copy-Item .env.example .env
```

### 2. Backend Setup (Python Virtual Environment)
```powershell
cd d:\raincast
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### 3. Run Database Migrations
```powershell
cd d:\raincast\backend
.\.venv\Scripts\python.exe -m alembic upgrade head
```

### 4. Fetch Historical Data & Train ML Rainfall Models (CPU)
```powershell
cd d:\raincast
.\backend\.venv\Scripts\python.exe ml\preprocessing\fetch_dataset.py
.\backend\.venv\Scripts\python.exe ml\training\train_models.py
```

### 5. Start the Backend API (Terminal 1)
```powershell
cd d:\raincast\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
Open Swagger API docs: `http://localhost:8000/docs`

### 6. Start the Frontend Web App (Terminal 2)
```powershell
cd d:\raincast\frontend
npm.cmd install
npm.cmd run dev
```
Open RAINCAST in your browser: `http://localhost:5173`

### 7. Optional: PostgreSQL + TimescaleDB via Docker Compose
```powershell
cd d:\raincast
docker compose up --build -d
```
Frontend: `http://localhost:8080` · Backend: `http://localhost:8000/api/v1`

### 8. Run Automated Tests
```powershell
# Backend + ML leakage tests
cd d:\raincast\backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend type-check, unit tests & production build
cd d:\raincast\frontend
npm.cmd run typecheck
npm.cmd test -- --run
npm.cmd run build
```

---

## Project Structure

```text
raincast/
├── frontend/               # React + TypeScript + Vite + MapLibre + Recharts PWA
├── backend/                # FastAPI modular monolith, SQLAlchemy, Alembic, providers, tests
├── ml/                     # Reproducible dataset fetch, feature eng, training, reports
├── data/                   # Raw/processed/reference dataset workspace
├── infrastructure/docker/  # Dockerfiles & Nginx reverse proxy config
├── docs/                   # Complete engineering documentation
├── .github/workflows/ci.yml
├── .env.example
├── docker-compose.yml
└── LICENSE
```

## Documentation Index
- [Architecture](docs/ARCHITECTURE.md)
- [Development Plan & Risk Register](docs/DEVELOPMENT_PLAN.md)
- [Data Sources & Licenses](docs/DATA_SOURCES.md)
- [API Integration Plan](docs/API_INTEGRATION_PLAN.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [ML & Anomaly Pipeline](docs/ML_PIPELINE.md)
- [Security Practices](docs/SECURITY.md)
- [Testing Guide](docs/TESTING.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)

## Known Limitations
- **IMD Official Feeds**: Live district warnings, station observations (`current_wx`), cyclone tracks, uncertainty cones, and lightning feeds require portal registration, API keys, JWT tokens, and static IP whitelisting on `api.imd.gov.in`.
- **RainViewer Free Tier**: Provides past ~2h radar frames only (`z ≤ 7`, Universal Blue). Future nowcast radar and satellite IR are discontinued on the public tier.
- **Open-Meteo Free Tier**: Strictly non-commercial use under CC BY 4.0.
- **News Feed**: No anonymous live IMD general news JSON API exists; Module 08 provides a verified official bulletin source-link directory.
- **ML Horizon**: Trained on daily ERA5 reanalysis (`next 24h daily total`), not operational sub-hourly radar nowcasting.

## License
MIT License — see [LICENSE](LICENSE). Third-party weather data remains governed by its respective provider licenses.
