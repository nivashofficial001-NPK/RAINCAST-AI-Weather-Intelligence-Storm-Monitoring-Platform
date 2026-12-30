# RAINCAST — Testing Strategy & Commands

## Test Suites

1. **Backend Unit & API Integration (`backend/tests/`)**:
   - `test_validation.py`: Coordinate bounds, numeric/NaN rejection, compass `FROM` convention.
   - `test_providers.py`: Open-Meteo query builder, IMD `AUTH_REQUIRED` behavior when unconfigured, RainViewer zoom/color limits.
   - `test_api.py`: Isolated SQLite test DB verifying health endpoints, seeded Indian cities, IMD auth status, empty storm state message, bulletin directory separation, synthetic test-fixture alert filtering & cyclone track serialization (no fake cone!), settings persistence, and security headers.
   - `test_ml_leakage.py`: Verifies strict chronological split (`train.max < val.min < test.min`), target alignment (`t+1`), and anomaly detection flagging on extreme weather inputs.

2. **Frontend Unit & Component (`frontend/tests/`)**:
   - `Badges.test.tsx`: Verifies distinct `OBSERVATION`, `FORECAST`, `AI PREDICTION`, `OFFICIAL WARNING` badges, provider status badges, IMD severity badges, and `"Unavailable"` fallback display.

## Running Tests (Windows 11 PowerShell)

```powershell
# Backend + ML tests
cd d:\raincast\backend
.\.venv\Scripts\python.exe -m pytest -v

# Backend linting
.\.venv\Scripts\python.exe -m ruff check app tests

# Frontend type-check, tests & production build
cd d:\raincast\frontend
npm.cmd run typecheck
npm.cmd test -- --run
npm.cmd run build
```
