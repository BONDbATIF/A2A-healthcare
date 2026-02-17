from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import uuid4


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def new_id() -> str:
    """Return a UUID4 string."""
    return str(uuid4())


def configure_logging(service_name: str) -> logging.Logger:
    """Configure and return a logger for a service."""
    logger = logging.getLogger(service_name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        fmt = "%(asctime)s %(levelname)s [%(name)s] %(message)s"
        handler.setFormatter(logging.Formatter(fmt))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger
