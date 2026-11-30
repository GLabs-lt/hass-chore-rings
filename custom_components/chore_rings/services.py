"""The `chore_rings.*` actions.

Each handler validates its input, resolves the chore and calls the chore
manager; none of them touch state directly.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .const import DOMAIN
from .coordinator import ChoreManager
from .models import (
    ChoreType,
    Notifications,
    Priority,
    RepeatFrom,
    Rotation,
    Season,
    Source,
    Status,
    Unit,
    UsageMode,
)
from .packs import PACKS, pack_chores

ATTR_CHORE_ID = "chore_id"
ATTR_ENTITY_ID = "entity_id"

SERVICE_COMPLETE = "complete"
SERVICE_SKIP = "skip"
SERVICE_SNOOZE = "snooze"
SERVICE_UNDO = "undo"
SERVICE_RESET = "reset"
SERVICE_CREATE = "create_chore"
SERVICE_UPDATE = "update_chore"
SERVICE_DELETE = "delete_chore"
SERVICE_PAUSE = "pause"
SERVICE_RESUME = "resume"
SERVICE_PAUSE_ALL = "pause_all"
SERVICE_RESUME_ALL = "resume_all"
SERVICE_GET_CHORES = "get_chores"
SERVICE_REASSIGN = "reassign"
SERVICE_GET_HISTORY = "get_history"
SERVICE_IMPORT = "import_chores"
SERVICE_MARK_DUE = "mark_due"


def _date_or_datetime(value: Any) -> date | datetime:
    """Accept a datetime, or a bare date (placed at the default due time)."""
    if isinstance(value, datetime | date):
        return value
    text = cv.string(value)
    if (day := dt_util.parse_date(text)) is not None:
        return day
    if (parsed := dt_util.parse_datetime(text)) is not None:
        return parsed
    raise vol.Invalid(f"Invalid date or datetime: {value}")


def _percent(value: Any) -> float:
    return vol.All(vol.Coerce(float), vol.Range(min=1, max=100))(value)


def _month(value: Any) -> int:
    return vol.All(vol.Coerce(int), vol.Range(min=1, max=12))(value)


# Code points that draw as emoji (an approximation of Extended_Pictographic).
_PICTOGRAPHS = (
    (0x00A9, 0x00A9),
    (0x00AE, 0x00AE),
    (0x203C, 0x203C),
    (0x2049, 0x2049),
    (0x2122, 0x2122),
    (0x2139, 0x2139),
    (0x2194, 0x21AA),
    (0x231A, 0x23FF),
    (0x24C2, 0x24C2),
    (0x25AA, 0x25FE),
    (0x2600, 0x27BF),
    (0x2934, 0x2935),
    (0x2B05, 0x2B55),
    (0x3030, 0x3030),
    (0x303D, 0x303D),
    (0x3297, 0x3299),
    (0x1F000, 0x1F1E5),
    (0x1F200, 0x1F3FA),
    (0x1F400, 0x1FAFF),
)
_ZWJ = "\u200d"
_VARIATION = {"\ufe0e", "\ufe0f"}
_KEYCAP = "\u20e3"


def _in(char: str, low: int, high: int) -> bool:
    return low <= ord(char) <= high


def _pictograph(char: str) -> bool:
    return any(_in(char, low, high) for low, high in _PICTOGRAPHS)


def _emoji_part(part: str) -> bool:
    """One pictograph, then an optional skin tone and variation selectors."""
    if not part or not _pictograph(part[0]):
        return False
    rest = [c for c in part[1:] if c not in _VARIATION]
    return not rest or (len(rest) == 1 and _in(rest[0], 0x1F3FB, 0x1F3FF))


def is_single_emoji(text: str) -> bool:
    """Whether `text` is exactly one emoji.

    That is a pictograph (with an optional skin tone), a ZWJ sequence of
    them, a flag or a keycap.
    """
    if len(text) == 2 and all(_in(c, 0x1F1E6, 0x1F1FF) for c in text):
        return True  # A country flag: two regional indicators.
    if text[:1] in "0123456789#*" and text[1:] in (_KEYCAP, "\ufe0f" + _KEYCAP):
        return True  # A keycap.
    if text[:1] == "\U0001f3f4" and len(text) > 2 and text[-1] == "\U000e007f":
        return all(_in(c, 0xE0020, 0xE007E) for c in text[1:-1])  # Tag flag.
    return all(_emoji_part(part) for part in text.split(_ZWJ))


def _emoji(value: Any) -> str | None:
    """Accept one emoji, or nothing ("" clears it)."""
    text = cv.string(value).strip()
    if not text:
        return None
    if not is_single_emoji(text):
        raise vol.Invalid(f"Emoji must be a single emoji: {value}")
    return text


TARGET = {
    vol.Exclusive(ATTR_CHORE_ID, "chore"): cv.string,
    vol.Exclusive(ATTR_ENTITY_ID, "chore"): cv.entity_id,
}

# A person, notify entity or service, or "assignee" (follows the rotation).
NOTIFY_TARGET = vol.Any("assignee", cv.entity_id)
PERSON = cv.entity_domain("person")

TRIGGERS = ["window_open", "due_soon", "due", "overdue", "escalation", "completed"]
NOTIFICATIONS_SCHEMA = vol.Schema(
    {
        vol.Optional("enabled"): cv.boolean,
        vol.Optional("targets"): vol.All(cv.ensure_list, [NOTIFY_TARGET]),
        vol.Optional("window_open"): cv.boolean,
        vol.Optional("due_soon"): cv.boolean,
        vol.Optional("due"): cv.boolean,
        vol.Optional("overdue"): cv.boolean,
        vol.Optional("overdue_repeat"): vol.Any(None, cv.time_period),
        vol.Optional("overdue_max"): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=100)
        ),
        vol.Optional("escalate_after"): vol.Any(
            None, vol.All(vol.Coerce(int), vol.Range(min=1, max=100))
        ),
        vol.Optional("escalation_targets"): vol.All(cv.ensure_list, [NOTIFY_TARGET]),
        vol.Optional("completed_by_other"): cv.boolean,
        vol.Optional("templates"): {vol.In(TRIGGERS): cv.string},
    }
)

# Fields shared by create_chore and update_chore, keyed by service field name.
CHORE_FIELDS: dict[Any, Any] = {
    vol.Optional("name"): vol.All(cv.string, vol.Length(min=1)),
    vol.Optional("type"): vol.Coerce(ChoreType),
    vol.Optional("start"): _date_or_datetime,
    vol.Optional("due_after"): vol.All(vol.Coerce(int), vol.Range(min=1)),
    vol.Optional("due_unit"): vol.Coerce(Unit),
    vol.Optional("repeats"): cv.boolean,
    vol.Optional("repeat_from"): vol.Coerce(RepeatFrom),
    vol.Optional("end"): _date_or_datetime,
    vol.Optional("grace_period"): cv.time_period,
    vol.Optional("icon"): vol.Any(None, cv.icon),
    vol.Optional("emoji"): vol.Any(None, _emoji),
    vol.Optional("area_id"): vol.Any(None, cv.string),
    vol.Optional("labels"): vol.All(cv.ensure_list, [cv.string]),
    vol.Optional("assignees"): vol.All(cv.ensure_list, [PERSON], vol.Unique()),
    vol.Optional("rotation"): vol.Coerce(Rotation),
    vol.Optional("priority"): vol.Coerce(Priority),
    vol.Optional("effort"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=1))),
    vol.Optional("due_soon_at"): vol.Any(None, _percent),
    vol.Optional("due_soon_before"): vol.Any(None, cv.time_period),
    vol.Optional("snooze_duration"): vol.Any(None, cv.time_period),
    vol.Optional("notes"): vol.Any(None, cv.string),
    vol.Optional("active"): cv.boolean,
    vol.Optional("season_start"): vol.Any(None, _month),
    vol.Optional("season_end"): vol.Any(None, _month),
    vol.Optional("notifications"): NOTIFICATIONS_SCHEMA,
    vol.Optional("usage_entity"): vol.Any(None, cv.entity_domain("sensor")),
    vol.Optional("usage_limit"): vol.Any(
        None, vol.All(vol.Coerce(float), vol.Range(min=0, min_included=False))
    ),
    vol.Optional("usage_mode"): vol.Coerce(UsageMode),
}

COMPLETE_SCHEMA = vol.Schema(
    {
        **TARGET,
        vol.Optional("completed_by"): cv.string,
        vol.Optional("completed_at"): cv.datetime,
        vol.Optional("note"): cv.string,
        vol.Optional("source", default=Source.SERVICE.value): vol.Coerce(Source),
    }
)
TARGET_SCHEMA = vol.Schema(TARGET)
SNOOZE_SCHEMA = vol.Schema(
    {
        **TARGET,
        vol.Exclusive("duration", "snooze"): cv.time_period,
        vol.Exclusive("until", "snooze"): cv.datetime,
    }
)
PAUSE_SCHEMA = vol.Schema({**TARGET, vol.Optional("until"): cv.datetime})
PAUSE_ALL_SCHEMA = vol.Schema({vol.Optional("until"): cv.datetime})
CREATE_SCHEMA = vol.Schema(
    {**CHORE_FIELDS, vol.Required("name"): vol.All(cv.string, vol.Length(min=1))}
)
UPDATE_SCHEMA = vol.Schema({**TARGET, **CHORE_FIELDS})
GET_CHORES_SCHEMA = vol.Schema(
    {
        vol.Optional("status"): vol.All(cv.ensure_list, [vol.Coerce(Status)]),
        vol.Optional("area_id"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional("label"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional("person"): vol.All(cv.ensure_list, [PERSON]),
    }
)
REASSIGN_SCHEMA = vol.Schema({**TARGET, vol.Optional("person"): vol.Any(None, PERSON)})
DELETE_SCHEMA = vol.Schema({**TARGET, vol.Optional("keep_history", default=True): bool})
IMPORT_SCHEMA = vol.Schema(
    {
        vol.Optional("packs", default=[]): vol.All(cv.ensure_list, [vol.In(PACKS)]),
        vol.Optional("chores", default=[]): vol.All(cv.ensure_list, [CREATE_SCHEMA]),
    }
)
GET_HISTORY_SCHEMA = vol.Schema(
    {
        **TARGET,
        vol.Optional("since"): cv.datetime,
        vol.Optional("person"): PERSON,
    }
)


def _manager(hass: HomeAssistant) -> ChoreManager:
    entries = hass.config_entries.async_entries(DOMAIN)
    if not entries or entries[0].state is not ConfigEntryState.LOADED:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="not_loaded"
        )
    return entries[0].runtime_data


def _chore_id(hass: HomeAssistant, manager: ChoreManager, data: dict) -> str:
    """Resolve `chore_id` or an entity of the chore to a chore id."""
    if chore_id := data.get(ATTR_CHORE_ID):
        manager.chore(chore_id)
        return chore_id
    if entity_id := data.get(ATTR_ENTITY_ID):
        entry = er.async_get(hass).async_get(entity_id)
        if entry is not None and entry.platform == DOMAIN:
            chore_id = entry.unique_id.split("_", 1)[0]
            if manager.has_chore(chore_id):
                return chore_id
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="unknown_entity",
            translation_placeholders={"entity_id": entity_id},
        )
    raise ServiceValidationError(
        translation_domain=DOMAIN, translation_key="chore_required"
    )


def chore_fields(
    manager: ChoreManager,
    data: dict[str, Any],
    current: dict[str, Any] | None = None,
    notifications: Notifications | None = None,
) -> dict[str, Any]:
    """Map action fields to chore model fields.

    `notifications` is the chore's current setting: given fields are merged
    into it, so an update can change one option without repeating the rest.
    """
    out: dict[str, Any] = {}
    renames = {"due_after": "due_every"}
    if "notifications" in data:
        base = notifications.as_dict() if notifications else {}
        out["notifications"] = Notifications.from_dict(
            {**base, **data["notifications"]}
        )
    for key, value in data.items():
        if key in (
            ATTR_CHORE_ID,
            ATTR_ENTITY_ID,
            "season_start",
            "season_end",
            "notifications",
        ):
            continue
        if (
            key in ("start", "end")
            and isinstance(value, date)
            and not isinstance(value, datetime)
        ):
            value = manager.at_default_time(value)
        elif key in ("start", "end") and isinstance(value, datetime):
            value = dt_util.as_utc(
                value if value.tzinfo else value.replace(tzinfo=manager.tz)
            )
        out[renames.get(key, key)] = value
    if "season_start" in data or "season_end" in data:
        start = data.get("season_start", (current or {}).get("season_start"))
        end = data.get("season_end", (current or {}).get("season_end"))
        if start is None and end is None:
            out["season"] = None
        elif start is None or end is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="season_incomplete"
            )
        else:
            out["season"] = Season(start, end)
    if out.get("grace_period") is None and "grace_period" in out:
        out["grace_period"] = timedelta(0)
    return out


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register all Chore Rings actions."""

    async def complete(call: ServiceCall) -> ServiceResponse:
        manager = _manager(hass)
        chore_id = _chore_id(hass, manager, call.data)
        completion = await manager.async_complete(
            chore_id,
            source=call.data["source"],
            completed_by=call.data.get("completed_by"),
            completed_at=call.data.get("completed_at"),
            note=call.data.get("note"),
            context=call.context,
        )
        return {"completion": completion.public_dict()}

    async def mark_due(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_mark_due(_chore_id(hass, manager, call.data), call.context)

    async def skip(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_skip(_chore_id(hass, manager, call.data), call.context)

    async def snooze(call: ServiceCall) -> ServiceResponse:
        manager = _manager(hass)
        until = await manager.async_snooze(
            _chore_id(hass, manager, call.data),
            duration=call.data.get("duration"),
            until=call.data.get("until"),
            context=call.context,
        )
        return {"snoozed_until": until.isoformat()}

    async def undo(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_undo(_chore_id(hass, manager, call.data), call.context)

    async def reset(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_reset(_chore_id(hass, manager, call.data), call.context)

    async def create(call: ServiceCall) -> ServiceResponse:
        manager = _manager(hass)
        chore = await manager.async_create_chore(
            chore_fields(manager, dict(call.data)), context=call.context
        )
        return {"chore": manager.describe(chore.id)}

    async def update(call: ServiceCall) -> ServiceResponse:
        manager = _manager(hass)
        chore_id = _chore_id(hass, manager, call.data)
        current = manager.chore(chore_id)
        season = current.season
        fields = chore_fields(
            manager,
            dict(call.data),
            {
                "season_start": season.start_month if season else None,
                "season_end": season.end_month if season else None,
            },
            current.notifications,
        )
        await manager.async_update_chore(chore_id, fields, context=call.context)
        return {"chore": manager.describe(chore_id)}

    async def delete(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_delete_chore(
            _chore_id(hass, manager, call.data),
            call.context,
            keep_history=call.data["keep_history"],
        )

    async def pause(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_pause(
            _chore_id(hass, manager, call.data), call.data.get("until"), call.context
        )

    async def resume(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_resume(_chore_id(hass, manager, call.data), call.context)

    async def pause_all(call: ServiceCall) -> None:
        await _manager(hass).async_pause_all(call.data.get("until"), call.context)

    async def resume_all(call: ServiceCall) -> None:
        await _manager(hass).async_resume_all(call.context)

    async def get_chores(call: ServiceCall) -> ServiceResponse:
        manager = _manager(hass)
        statuses = {s.value for s in call.data.get("status", [])}
        areas = set(call.data.get("area_id", []))
        labels = set(call.data.get("label", []))
        people = set(call.data.get("person", []))
        chores = []
        for chore_id in manager.sorted_ids():
            info = manager.describe(chore_id)
            if statuses and info["status"] not in statuses:
                continue
            if areas and info["area"] not in areas:
                continue
            if labels and not labels & set(info["labels"]):
                continue
            if people and not people & set(manager.responsible(chore_id)):
                continue
            chores.append(info)
        return {"chores": chores}

    async def reassign(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_reassign(
            _chore_id(hass, manager, call.data), call.data.get("person"), call.context
        )

    async def get_history(call: ServiceCall) -> ServiceResponse:
        manager = _manager(hass)
        chore_id = _chore_id(hass, manager, call.data)
        since = call.data.get("since")
        since = dt_util.as_utc(since) if since else None
        person = call.data.get("person")
        completions = [
            c.public_dict()
            for c in reversed(manager.completions(chore_id))
            if (since is None or c.completed_at >= since)
            and (person is None or c.completed_by == person)
        ]
        summary = await manager.statistics.async_summary(chore_id, since)
        return {
            "chore_id": chore_id,
            "name": manager.chore(chore_id).name,
            "completions": completions,
            "summary": summary,
        }

    async def import_chores(call: ServiceCall) -> ServiceResponse:
        manager = _manager(hass)
        fields = pack_chores(manager, call.data["packs"])
        fields += [chore_fields(manager, dict(c)) for c in call.data["chores"]]
        created, skipped = await manager.async_import_chores(fields, call.context)
        return {
            "created": [manager.describe(c.id) for c in created],
            "skipped": skipped,
        }

    optional = SupportsResponse.OPTIONAL
    services: list[tuple[str, Any, vol.Schema, SupportsResponse]] = [
        (SERVICE_COMPLETE, complete, COMPLETE_SCHEMA, optional),
        (SERVICE_SKIP, skip, TARGET_SCHEMA, SupportsResponse.NONE),
        (SERVICE_MARK_DUE, mark_due, TARGET_SCHEMA, SupportsResponse.NONE),
        (SERVICE_SNOOZE, snooze, SNOOZE_SCHEMA, optional),
        (SERVICE_UNDO, undo, TARGET_SCHEMA, SupportsResponse.NONE),
        (SERVICE_RESET, reset, TARGET_SCHEMA, SupportsResponse.NONE),
        (SERVICE_CREATE, create, CREATE_SCHEMA, optional),
        (SERVICE_UPDATE, update, UPDATE_SCHEMA, optional),
        (SERVICE_DELETE, delete, DELETE_SCHEMA, SupportsResponse.NONE),
        (SERVICE_PAUSE, pause, PAUSE_SCHEMA, SupportsResponse.NONE),
        (SERVICE_RESUME, resume, TARGET_SCHEMA, SupportsResponse.NONE),
        (SERVICE_PAUSE_ALL, pause_all, PAUSE_ALL_SCHEMA, SupportsResponse.NONE),
        (SERVICE_RESUME_ALL, resume_all, vol.Schema({}), SupportsResponse.NONE),
        (SERVICE_GET_CHORES, get_chores, GET_CHORES_SCHEMA, SupportsResponse.ONLY),
        (SERVICE_REASSIGN, reassign, REASSIGN_SCHEMA, SupportsResponse.NONE),
        (SERVICE_IMPORT, import_chores, IMPORT_SCHEMA, optional),
        (
            SERVICE_GET_HISTORY,
            get_history,
            GET_HISTORY_SCHEMA,
            SupportsResponse.ONLY,
        ),
    ]
    for name, handler, schema, supports in services:
        hass.services.async_register(
            DOMAIN, name, handler, schema=schema, supports_response=supports
        )
