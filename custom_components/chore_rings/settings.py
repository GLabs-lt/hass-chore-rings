"""Household-wide settings, read from the config entry."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import time, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.util import dt as dt_util

from .const import (
    CONF_DEFAULT_DUE_TIME,
    CONF_DEFAULT_TARGETS,
    CONF_DIGEST_SPEAKERS,
    CONF_DIGEST_TARGETS,
    CONF_DIGEST_TIME,
    CONF_DUE_SOON_AT,
    CONF_DUE_SOON_BEFORE,
    CONF_GRACE_PERIOD,
    CONF_HOME_ONLY,
    CONF_MINIMAL_ENTITIES,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_TTS_ENGINE,
    CONF_WEEKLY_SUMMARY,
    DEFAULT_DUE_SOON_AT,
    DEFAULT_DUE_TIME,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
)
from .scheduler import Thresholds


@dataclass(slots=True)
class Settings:
    """Global settings from the config entry."""

    default_due_time: time = time(9, 0)
    thresholds: Thresholds = field(default_factory=Thresholds)
    default_grace_period: timedelta = timedelta(0)
    minimal_entities: bool = False
    quiet_start: time | None = time(22, 0)
    quiet_end: time | None = time(7, 0)
    default_targets: list[str] = field(default_factory=list)
    home_only: bool = False
    digest_time: time | None = None
    digest_targets: list[str] = field(default_factory=list)
    weekly_summary: bool = False
    # media_player.* / assist_satellite.* entities that read the digest aloud.
    digest_speakers: list[str] = field(default_factory=list)
    tts_engine: str | None = None

    @classmethod
    def from_entry(cls, entry: ConfigEntry) -> Settings:
        """Read settings from entry data, overridden by options."""
        conf = {**entry.data, **entry.options}
        due_time = dt_util.parse_time(conf.get(CONF_DEFAULT_DUE_TIME, DEFAULT_DUE_TIME))
        before = _duration(conf.get(CONF_DUE_SOON_BEFORE))
        grace = _duration(conf.get(CONF_GRACE_PERIOD)) or timedelta(0)
        due_soon_at = conf.get(CONF_DUE_SOON_AT, DEFAULT_DUE_SOON_AT)
        return cls(
            default_due_time=due_time or time(9, 0),
            thresholds=Thresholds(
                due_soon_at=float(due_soon_at) if due_soon_at else None,
                due_soon_before=before or None,
            ),
            default_grace_period=grace,
            minimal_entities=bool(conf.get(CONF_MINIMAL_ENTITIES, False)),
            quiet_start=_time(conf.get(CONF_QUIET_START, DEFAULT_QUIET_START)),
            quiet_end=_time(conf.get(CONF_QUIET_END, DEFAULT_QUIET_END)),
            default_targets=list(conf.get(CONF_DEFAULT_TARGETS) or []),
            home_only=bool(conf.get(CONF_HOME_ONLY, False)),
            digest_time=_time(conf.get(CONF_DIGEST_TIME)),
            digest_targets=list(conf.get(CONF_DIGEST_TARGETS) or []),
            weekly_summary=bool(conf.get(CONF_WEEKLY_SUMMARY, False)),
            digest_speakers=list(conf.get(CONF_DIGEST_SPEAKERS) or []),
            tts_engine=conf.get(CONF_TTS_ENGINE) or None,
        )


def _time(value: Any) -> time | None:
    """Parse an optional time of day from a config entry."""
    if not value:
        return None
    return value if isinstance(value, time) else dt_util.parse_time(str(value))


def _duration(value: Any) -> timedelta | None:
    """Parse a duration from a config entry (selector dict or seconds)."""
    if value is None:
        return None
    if isinstance(value, timedelta):
        return value
    if isinstance(value, dict):
        return timedelta(**{k: float(v) for k, v in value.items() if v})
    return timedelta(seconds=float(value))
