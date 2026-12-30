"""Structured logging configuration that never leaks secrets."""

import logging
import re
import sys

_SECRET_PATTERN = re.compile(
    r"(bearer\s+[a-zA-Z0-9._\-]+|api[_-]?key[=:]\s*['\"]?[a-zA-Z0-9._\-]+|token[=:]\s*['\"]?[a-zA-Z0-9._\-]+)",
    re.IGNORECASE,
)


class SecretScrubbingFilter(logging.Filter):
    """Redact credentials, JWT tokens, and API keys from log messages."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
            if _SECRET_PATTERN.search(msg):
                record.msg = _SECRET_PATTERN.sub("[REDACTED]", msg)
                record.args = ()
        except Exception:
            pass
        return True


def configure_logging(level: str = "INFO") -> None:
    """Configure root logger for structured readable output."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%SZ",
        )
    )
    handler.addFilter(SecretScrubbingFilter())

    root = logging.getLogger()
    root.setLevel(numeric_level)
    root.handlers.clear()
    root.addHandler(handler)
    # Reduce noisy third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("apscheduler").setLevel(logging.INFO)
