"""Shared model helpers."""
from datetime import datetime, timezone

from ..extensions import db


def utcnow():
    """Current time as naive UTC. MySQL DATETIME has no timezone, so we always store UTC."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def isoformat_utc(value):
    """Serialize a stored UTC datetime as ISO 8601 with a 'Z' suffix, e.g. 2026-11-29T01:51:00Z."""
    if value is None:
        return None
    return value.replace(microsecond=0).isoformat() + "Z"


class TimestampMixin:
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)
