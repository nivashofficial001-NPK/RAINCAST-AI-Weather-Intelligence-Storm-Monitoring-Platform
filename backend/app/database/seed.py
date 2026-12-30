"""Reference seed data: Indian monitoring cities, provider registry, and official bulletin directory."""

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.weather import Location, UserPreference, WeatherSource

INDIA_REFERENCE_LOCATIONS = [
    {"name": "Chennai", "state": "Tamil Nadu", "district": "Chennai", "latitude": 13.0827, "longitude": 80.2707, "imd_station_id": "43279"},
    {"name": "Coimbatore", "state": "Tamil Nadu", "district": "Coimbatore", "latitude": 11.0168, "longitude": 76.9558, "imd_station_id": "43321"},
    {"name": "Madurai", "state": "Tamil Nadu", "district": "Madurai", "latitude": 9.9252, "longitude": 78.1198, "imd_station_id": "43359"},
    {"name": "Tiruchirappalli", "state": "Tamil Nadu", "district": "Tiruchirappalli", "latitude": 10.7905, "longitude": 78.7047, "imd_station_id": "43344"},
    {"name": "Thoothukudi", "state": "Tamil Nadu", "district": "Thoothukudi", "latitude": 8.7642, "longitude": 78.1348, "imd_station_id": "43371"},
    {"name": "Puducherry", "state": "Puducherry", "district": "Puducherry", "latitude": 11.9416, "longitude": 79.8083, "imd_station_id": "43328"},
    {"name": "Bengaluru", "state": "Karnataka", "district": "Bengaluru Urban", "latitude": 12.9716, "longitude": 77.5946, "imd_station_id": "43295"},
    {"name": "Hyderabad", "state": "Telangana", "district": "Hyderabad", "latitude": 17.3850, "longitude": 78.4867, "imd_station_id": "43128"},
    {"name": "Visakhapatnam", "state": "Andhra Pradesh", "district": "Visakhapatnam", "latitude": 17.6868, "longitude": 83.2185, "imd_station_id": "43150"},
    {"name": "Kochi", "state": "Kerala", "district": "Ernakulam", "latitude": 9.9312, "longitude": 76.2673, "imd_station_id": "43353"},
    {"name": "Thiruvananthapuram", "state": "Kerala", "district": "Thiruvananthapuram", "latitude": 8.5241, "longitude": 76.9366, "imd_station_id": "43371"},
    {"name": "Mumbai", "state": "Maharashtra", "district": "Mumbai", "latitude": 19.0760, "longitude": 72.8777, "imd_station_id": "43003"},
    {"name": "Kolkata", "state": "West Bengal", "district": "Kolkata", "latitude": 22.5726, "longitude": 88.3639, "imd_station_id": "42809"},
    {"name": "Bhubaneswar", "state": "Odisha", "district": "Khordha", "latitude": 20.2961, "longitude": 85.8245, "imd_station_id": "42971"},
    {"name": "New Delhi", "state": "Delhi", "district": "New Delhi", "latitude": 28.6139, "longitude": 77.2090, "imd_station_id": "42182"},
    {"name": "Ahmedabad", "state": "Gujarat", "district": "Ahmedabad", "latitude": 23.0225, "longitude": 72.5714, "imd_station_id": "42647"},
    {"name": "Jaipur", "state": "Rajasthan", "district": "Jaipur", "latitude": 26.9124, "longitude": 75.7873, "imd_station_id": "42348"},
    {"name": "Guwahati", "state": "Assam", "district": "Kamrup Metropolitan", "latitude": 26.1445, "longitude": 91.7362, "imd_station_id": "42410"},
]

WEATHER_SOURCES_SEED = [
    {
        "provider_name": "open_meteo",
        "display_name": "Open-Meteo Weather API",
        "source_type": "FORECAST",
        "source_url": "https://open-meteo.com/en/docs",
        "attribution": "Weather data by Open-Meteo.com (CC BY 4.0). Non-commercial free tier.",
        "license_note": "CC BY 4.0 — Free tier for non-commercial use only (600/min, 5,000/hr, 10,000/day).",
        "status": "UNAVAILABLE",
        "status_message": "Not yet fetched in this session.",
    },
    {
        "provider_name": "imd",
        "display_name": "India Meteorological Department (IMD) API",
        "source_type": "OFFICIAL_WARNING",
        "source_url": "https://api.imd.gov.in/public/api_reference.html",
        "attribution": "Official weather data and warnings courtesy of India Meteorological Department (IMD), Ministry of Earth Sciences, Government of India.",
        "license_note": "Requires registration, JWT Bearer token, API key, and static IP whitelisting on api.imd.gov.in.",
        "status": "AUTH_REQUIRED",
        "status_message": "IMD API credentials not configured. Set IMD_ACCESS_MODE, IMD_API_TOKEN, and IMD_API_KEY in backend .env after portal registration and IP whitelisting.",
    },
    {
        "provider_name": "rainviewer",
        "display_name": "RainViewer Public Radar API",
        "source_type": "RADAR",
        "source_url": "https://www.rainviewer.com/api.html",
        "attribution": "Weather data by RainViewer. Free public API provides past radar frames (z <= 7, Universal Blue).",
        "license_note": "Personal/educational/small community use; 100 req/min/IP. Nowcast & satellite IR discontinued on free tier.",
        "status": "UNAVAILABLE",
        "status_message": "Not yet fetched in this session.",
    },
    {
        "provider_name": "raincast_ml",
        "display_name": "RAINCAST Local ML Pipeline",
        "source_type": "AI_PREDICTION",
        "source_url": "https://github.com/raincast",
        "attribution": "Experimental AI predictions generated locally by RAINCAST scikit-learn / XGBoost models. Not an official forecast or warning.",
        "license_note": "MIT License — trained on permitted historical reanalysis data (CC BY 4.0).",
        "status": "UNAVAILABLE",
        "status_message": "No trained model loaded yet. Run ml/training/train_models.py to train and register models.",
    },
]

OFFICIAL_BULLETIN_DIRECTORY = [
    {
        "id": "imd-main",
        "headline": "IMD All-India Weather Bulletins & Press Releases",
        "agency": "India Meteorological Department (IMD)",
        "category": "National Weather Bulletin",
        "region": "All India",
        "source_url": "https://mausam.imd.gov.in/",
        "summary": "Official daily press releases, monsoon updates, severe weather warnings, and satellite/radar portals from IMD New Delhi.",
        "note": "External official portal link — live RSS/JSON news ingestion is not anonymously provided.",
    },
    {
        "id": "imd-rsmc-cyclone",
        "headline": "RSMC New Delhi — Tropical Cyclone Bulletins & Advisories",
        "agency": "IMD RSMC New Delhi",
        "category": "Cyclone Advisory",
        "region": "North Indian Ocean (Bay of Bengal & Arabian Sea)",
        "source_url": "https://rsmcnewdelhi.imd.gov.in/",
        "summary": "Authorized Regional Specialized Meteorological Centre advisories, cyclone tracks, cone of uncertainty PDFs, and coastal warnings.",
        "note": "External official portal link — consult for authoritative cyclone safety decisions.",
    },
    {
        "id": "imd-chennai",
        "headline": "Regional Meteorological Centre (RMC) Chennai Bulletins",
        "agency": "IMD RMC Chennai",
        "category": "Regional Bulletin",
        "region": "Tamil Nadu, Puducherry & Karaikal",
        "source_url": "https://mausam.imd.gov.in/chennai/",
        "summary": "Daily weather reports, district forecasts, fishermen warnings, and heavy rainfall bulletins for Tamil Nadu and Puducherry.",
        "note": "External official portal link.",
    },
    {
        "id": "ndma-sachet",
        "headline": "NDMA Sachet — Common Alerting Protocol (CAP) Portal",
        "agency": "National Disaster Management Authority (NDMA)",
        "category": "Disaster Alerts",
        "region": "All India",
        "source_url": "https://sachet.ndma.gov.in/",
        "summary": "Official geo-targeted disaster alerts aggregated across Indian meteorological, hydrological, and state disaster agencies.",
        "note": "External official portal link.",
    },
    {
        "id": "incois-ocean",
        "headline": "INCOIS High Wave, Storm Surge & Tsunami Advisories",
        "agency": "Indian National Centre for Ocean Information Services",
        "category": "Marine & Coastal",
        "region": "Indian Coastline",
        "source_url": "https://incois.gov.in/",
        "summary": "Official ocean state forecasts, swell surge alerts, and coastal hazard bulletins for maritime safety.",
        "note": "External official portal link.",
    },
    {
        "id": "imd-damini",
        "headline": "IMD Lightning Awareness & Damini Resources",
        "agency": "IMD / IITM Pune",
        "category": "Thunderstorm & Lightning",
        "region": "All India",
        "source_url": "https://mausam.imd.gov.in/",
        "summary": "Official thunderstorm safety advisories. Real-time programmatic lightning feeds require authorized IMD API access.",
        "note": "External official portal link.",
    },
]


def seed_database(db: Session) -> None:
    """Idempotently populate reference Indian cities, weather sources, and default preferences."""
    settings = get_settings()

    for loc in INDIA_REFERENCE_LOCATIONS:
        existing = (
            db.query(Location)
            .filter(Location.name == loc["name"], Location.state == loc["state"])
            .first()
        )
        if not existing:
            db.add(
                Location(
                    name=loc["name"],
                    state=loc["state"],
                    district=loc["district"],
                    country="India",
                    latitude=loc["latitude"],
                    longitude=loc["longitude"],
                    location_type="city",
                    imd_station_id=loc.get("imd_station_id"),
                )
            )

    for src in WEATHER_SOURCES_SEED:
        existing = (
            db.query(WeatherSource)
            .filter(WeatherSource.provider_name == src["provider_name"])
            .first()
        )
        if not existing:
            status = src["status"]
            status_message = src["status_message"]
            if src["provider_name"] == "imd" and settings.imd_configured:
                status = "UNAVAILABLE"
                status_message = "IMD credentials configured; awaiting first successful fetch."
            db.add(
                WeatherSource(
                    provider_name=src["provider_name"],
                    display_name=src["display_name"],
                    source_type=src["source_type"],
                    source_url=src["source_url"],
                    attribution=src["attribution"],
                    license_note=src["license_note"],
                    status=status,
                    status_message=status_message,
                )
            )

    db.flush()

    chennai = db.query(Location).filter(Location.name == settings.default_location_name).first()
    prefs = db.query(UserPreference).filter(UserPreference.profile_key == "default").first()
    if not prefs:
        db.add(
            UserPreference(
                profile_key="default",
                default_location_id=chennai.id if chennai else None,
                preferred_units={
                    "temperature": "C",
                    "wind_speed": "km/h",
                    "precipitation": "mm",
                    "pressure": "hPa",
                },
                notification_preferences={
                    "in_app_enabled": True,
                    "browser_notifications": False,
                    "min_severity": "YELLOW",
                },
                demo_mode=settings.demo_mode,
            )
        )

    db.commit()
