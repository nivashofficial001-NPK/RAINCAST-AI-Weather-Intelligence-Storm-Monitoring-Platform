# RAINCAST — Data Sources, Licenses & Attribution

Every data source used by RAINCAST is tracked in the database (`weather_sources` table) and surfaced in the **Data Sources** UI page and footer attributions.

## 1. Open-Meteo (Weather Forecast, Geocoding & Historical Archive)

- **Role in RAINCAST**: Primary accessible weather forecast provider (`FORECAST`), city/location geocoding search, and historical archive dataset provider for analytics & ML training.
- **Endpoints Used**:
  - Forecast: `https://api.open-meteo.com/v1/forecast`
  - Geocoding: `https://geocoding-api.open-meteo.com/v1/search`
  - Historical Archive: `https://archive-api.open-meteo.com/v1/archive`
- **Authentication**: None required for non-commercial free tier.
- **Rate Limits (Free Non-Commercial Tier)**: 600 calls/min, 5,000 calls/hour, 10,000 calls/day per IP.
- **License & Terms**: Creative Commons Attribution 4.0 International (**CC BY 4.0**). Free tier is strictly for **non-commercial** use (personal, educational, open-source, research). Commercial deployments require a paid Open-Meteo plan.
- **Mandatory Attribution**: *"Weather data by Open-Meteo.com (CC BY 4.0)"*.
- **Critical Classification Note**: Open-Meteo provides numerical weather prediction (NWP) model output and reanalysis — **not** direct physical weather station observations and **not** official government warnings.

## 2. India Meteorological Department (IMD) API Platform

- **Role in RAINCAST**: Primary official Indian authority for station observations (`OBSERVATION`), official city/district forecasts (`FORECAST`), official district warnings/nowcasts (`OFFICIAL_WARNING`), cyclone tracks & uncertainty cones (`OBSERVATION` / `OFFICIAL_WARNING`), Doppler radar imagery, lightning feeds, and sunrise/sunset metadata.
- **Official Portal & Reference**:
  - Portal: `https://api.imd.gov.in/public/`
  - Reference: `https://api.imd.gov.in/public/api_reference.html`
- **Authentication**: **Multi-layered** — requires portal account registration, API Key (`DEV` / `PROD`), **static public IP whitelisting / server-IP binding**, and **JWT Bearer token** authentication. Not anonymously accessible.
- **Data Access Rules**: Local caching recommended; explicit IMD attribution required; respect rate limits during severe weather events.
- **License & Attribution**: *"Official weather data & warnings courtesy of India Meteorological Department (IMD), Ministry of Earth Sciences, Government of India."*
- **Setup When Credentials Are Unavailable**: RAINCAST runs in `AUTH_REQUIRED` mode for IMD, displays the setup checklist in the Data Sources module, and **never** fabricates IMD responses or converts Open-Meteo forecasts into official warnings.

## 3. RainViewer Public Weather Radar API

- **Role in RAINCAST**: Animated past weather radar tile overlay on the MapLibre live map.
- **Metadata Endpoint**: `https://api.rainviewer.com/public/weather-maps.json`
- **Tile Template**: `{host}{path}/{size}/{z}/{x}/{y}/2/1_1.png` (Universal Blue color ID `2`, smooth + snow options).
- **Authentication**: None required.
- **Current Free Public Tier Limitations (Verified)**:
  - **Past radar frames only** (typically ~2 hours in ~10-minute intervals under `radar.past`).
  - **Nowcast / future radar frames discontinued** on the public free API.
  - **Satellite IR layer discontinued** on the public free API.
  - **Maximum zoom level capped at `z <= 7`**.
  - **Color scheme restricted to Universal Blue (`2`)**; PNG format only.
  - **Rate limit**: 100 requests per IP per minute.
- **License & Terms**: Free for personal, educational, and small community projects.
- **Mandatory Attribution**: *"Weather data by RainViewer"*.

## 4. Base Map Tile Provider (MapLibre GL JS)

- **Default Style**: Configurable via `VITE_MAP_STYLE_URL` (default: CartoDB Dark Matter GL style `https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json`).
- **OSM Policy Compliance**: RAINCAST does **not** depend on the public OpenStreetMap standard tile servers (`tile.openstreetmap.org`) for production traffic, complying with [OSM Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/).
- **Attribution**: `© OpenStreetMap contributors © CARTO`.

## 5. Historical Rainfall Open Datasets (India)

- **data.gov.in Rainfall Catalog**: `https://data.gov.in/catalog/rainfall-india` (Open Government Data License — India; verify per-dataset license before downloading/redistribution).
- **IMD Pune Data Supply Portal**: `https://dsp.imdpune.gov.in/home_freedataaccess.php` (Free research/educational gridded data subject to IMD terms).
- **Open-Meteo Historical Archive (ERA5/ERA5-Land reanalysis)**: Used for reproducible local ML training on Chennai hourly/daily weather data with full CC BY 4.0 provenance stored in `ml/reports/`.
- **Rule**: Never silently combine datasets with incompatible units (e.g., mm/day vs mm/month) or temporal resolutions.

## 6. Official Bulletin Source-Link Directory (Module 08)

Because no open unauthenticated government news JSON API is guaranteed, Module 08 exposes verified official source links rather than scraping untrusted sites:
- **IMD Press Releases & Bulletins**: `https://mausam.imd.gov.in/`
- **IMD RSMC New Delhi (Tropical Cyclones)**: `https://rsmcnewdelhi.imd.gov.in/`
- **IMD Regional Meteorological Centre, Chennai**: `https://mausam.imd.gov.in/chennai/`
- **NDMA Sachet (CAP Alerts)**: `https://sachet.ndma.gov.in/`
- **INCOIS Ocean & Tsunami Advisories**: `https://incois.gov.in/`
