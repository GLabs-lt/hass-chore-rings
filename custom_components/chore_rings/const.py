"""Constants for the Chore Rings integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "chore_rings"
NAME: Final = "Chore Rings"

# Config entry data / options
CONF_HOUSEHOLD_NAME: Final = "household_name"
CONF_DEFAULT_DUE_TIME: Final = "default_due_time"
CONF_DUE_SOON_AT: Final = "due_soon_at"
CONF_DUE_SOON_BEFORE: Final = "due_soon_before"
CONF_GRACE_PERIOD: Final = "grace_period"
CONF_MINIMAL_ENTITIES: Final = "minimal_entities"
CONF_QUIET_START: Final = "quiet_start"
CONF_QUIET_END: Final = "quiet_end"
CONF_DEFAULT_TARGETS: Final = "default_targets"
CONF_HOME_ONLY: Final = "home_only"
CONF_DIGEST_TIME: Final = "digest_time"
CONF_DIGEST_TARGETS: Final = "digest_targets"
CONF_WEEKLY_SUMMARY: Final = "weekly_summary"
CONF_DIGEST_SPEAKERS: Final = "digest_speakers"
CONF_TTS_ENGINE: Final = "tts_engine"
CONF_STARTER_PACKS: Final = "starter_packs"

DEFAULT_HOUSEHOLD_NAME: Final = "Home"
DEFAULT_DUE_TIME: Final = "09:00:00"
DEFAULT_DUE_SOON_AT: Final = 80.0
DEFAULT_SNOOZE: Final = timedelta(days=1)
DEFAULT_QUIET_START: Final = "22:00:00"
DEFAULT_QUIET_END: Final = "07:00:00"
# Chores crossing the same threshold this close together share one message.
GROUP_WINDOW: Final = timedelta(minutes=15)

# Undo is offered for this long after a completion is logged.
UNDO_WINDOW: Final = timedelta(minutes=10)
# Completions kept per chore in the store (older ones live in statistics).
MAX_COMPLETIONS_PER_CHORE: Final = 500
# Progress is capped here (full ring plus a full overflow arc).
MAX_PROGRESS: Final = 200.0
# Progress sensors refresh at most this often.
PROGRESS_STEP: Final = timedelta(minutes=15)
PROGRESS_STEP_SHORT: Final = timedelta(minutes=1)

STORAGE_KEY: Final = f"{DOMAIN}.chores"
STORAGE_VERSION: Final = 1
STORAGE_MINOR_VERSION: Final = 2

# Dispatcher signals
SIGNAL_CHORE_ADDED: Final = f"{DOMAIN}_chore_added"
# Sent with the chore manager whenever anything changed, and once it is set
# up, so card subscriptions carry on across reloads of the config entry.
SIGNAL_UPDATED: Final = f"{DOMAIN}_updated"

# Events fired on the bus
EVENT_COMPLETED: Final = f"{DOMAIN}_completed"
EVENT_STATUS_CHANGED: Final = f"{DOMAIN}_status_changed"
EVENT_SNOOZED: Final = f"{DOMAIN}_snoozed"
EVENT_SKIPPED: Final = f"{DOMAIN}_skipped"
EVENT_CREATED: Final = f"{DOMAIN}_created"
EVENT_DELETED: Final = f"{DOMAIN}_deleted"
EVENT_REASSIGNED: Final = f"{DOMAIN}_reassigned"
EVENT_NOTIFICATION_ACTION: Final = f"{DOMAIN}_notification_action"

# Entity ids that are fixed by the spec
TODO_ENTITY_ID: Final = "todo.chore_rings"
CALENDAR_ENTITY_ID: Final = "calendar.chore_rings"
