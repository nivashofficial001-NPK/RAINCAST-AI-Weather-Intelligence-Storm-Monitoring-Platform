"""UTC and Asia/Kolkata (IST) timestamp helpers."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def utc_now() -> datetime:
    """Return timezone-aware current UTC datetime."""
    return datetime.now(UTC)


def ensure_utc(dt: datetime | None) -> datetime | None:
    """Convert any datetime to timezone-aware UTC."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def to_ist_iso(dt: datetime | None) -> str | None:
    """Format a datetime as ISO-8601 string in Asia/Kolkata."""
    if dt is None:
        return None
    return ensure_utc(dt).astimezone(IST).isoformat()


def is_stale(ts: datetime | None, max_age_minutes: int) -> bool:
    """Return True if timestamp is missing or older than max_age_minutes."""
    if ts is None:
        return True
    age = utc_now() - ensure_utc(ts)
    return age > timedelta(minutes=max_age_minutes)
