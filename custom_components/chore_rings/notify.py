"""The notification engine.

The chore manager asks the notifier after every change. The notifier decides
from the chore's status and what it already sent this cycle whether anything
is due to go out, so checks are idempotent: a restart, the end of quiet hours
or someone coming home just runs the check again.

Notifications are off by default and enabled per chore. Targets are persons
(resolved to their Companion app devices), `notify.*` entities or `notify.*`
services; without targets the household default is used, and without that a
persistent notification. Companion app notifications carry Done / Snooze 1h /
Tomorrow / Skip buttons and use the chore id as tag, so a newer reminder
replaces an older one and completing clears it everywhere.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.components import persistent_notification
from homeassistant.const import STATE_HOME
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, TemplateError
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.helpers.event import (
    async_track_point_in_time,
    async_track_state_change_event,
    async_track_time_change,
)
from homeassistant.helpers.template import Template
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util, slugify

from .const import DOMAIN, EVENT_NOTIFICATION_ACTION, GROUP_WINDOW
from .models import Chore, Completion, Priority, Source, Status, Trigger

if TYPE_CHECKING:
    from .coordinator import ChoreManager

_LOGGER = logging.getLogger(__name__)

ACTION_PREFIX = "CHORE_RINGS"
ACTIONS = ("DONE", "SNOOZE_1H", "TOMORROW", "SKIP")
GROUP_TAG = f"{DOMAIN}_group"
NOTIFY_EVENT = "mobile_app_notification_action"
# Statuses in which nothing is sent.
QUIET_STATUSES = frozenset(
    {
        Status.SCHEDULED,
        Status.SNOOZED,
        Status.PAUSED,
        Status.OUT_OF_SEASON,
        Status.DONE,
    }
)


@dataclass(slots=True)
class Resolved:
    """Where one message goes."""

    # notify services (domain "notify") that accept data (actions, tag).
    services: set[str] = field(default_factory=set)
    # Companion app services: get actions and tags.
    mobile: set[str] = field(default_factory=set)
    # notify.* entities: plain text only.
    entities: set[str] = field(default_factory=set)

    def __bool__(self) -> bool:
        """Return True if there is anywhere to send."""
        return bool(self.services or self.mobile or self.entities)


# Dynamic target: whoever is responsible for the chore now.
ASSIGNEE = "assignee"


def in_quiet_hours(now: time, start: time | None, end: time | None) -> bool:
    """Return True if a local time of day is inside quiet hours (may span midnight)."""
    if start is None or end is None or start == end:
        return False
    if start < end:
        return start <= now < end
    return now >= start or now < end


def quiet_hours_end(
    now: datetime, start: time | None, end: time | None
) -> datetime | None:
    """Return when the current quiet hours end, or None outside them."""
    local = dt_util.as_local(now)
    if not in_quiet_hours(local.time(), start, end):
        return None
    assert end is not None
    candidate = local.replace(hour=end.hour, minute=end.minute, second=0, microsecond=0)
    if candidate <= local:
        candidate += timedelta(days=1)
    return dt_util.as_utc(candidate)


class Notifier:
    """Sends chore notifications for the chore manager."""

    def __init__(self, hass: HomeAssistant, manager: ChoreManager) -> None:
        """Create the notifier; call `async_setup` to start it."""
        self.hass = hass
        self.manager = manager
        self._unsubs: list[CALLBACK_TYPE] = []
        self._timers: dict[str, CALLBACK_TYPE] = {}
        self._quiet_timer: CALLBACK_TYPE | None = None
        self._person_unsub: CALLBACK_TYPE | None = None
        self._watched: list[str] = []
        self._texts: dict[str, str] = {}

    @property
    def settings(self):
        """Return the manager's global settings."""
        return self.manager.settings

    # ------------------------------------------------------------------
    # Lifecycle

    async def async_setup(self) -> None:
        """Load message texts and start listening."""
        await self._load_texts()
        self._unsubs.append(
            self.hass.bus.async_listen(NOTIFY_EVENT, self._handle_action)
        )
        self.async_update_watched()
        if (digest := self.settings.digest_time) is not None:
            self._unsubs.append(
                async_track_time_change(
                    self.hass,
                    self._handle_digest,
                    hour=digest.hour,
                    minute=digest.minute,
                    second=0,
                )
            )
        if self.settings.weekly_summary:
            self._unsubs.append(
                async_track_time_change(
                    self.hass, self._handle_weekly, hour=18, minute=0, second=0
                )
            )

    @callback
    def async_unload(self) -> None:
        """Stop timers and listeners."""
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        for unsub in self._timers.values():
            unsub()
        self._timers.clear()
        if self._quiet_timer:
            self._quiet_timer()
            self._quiet_timer = None
        if self._person_unsub:
            self._person_unsub()
            self._person_unsub = None

    async def _load_texts(self) -> None:
        language = self.hass.config.language
        prefix = f"component.{DOMAIN}.common."
        texts = await async_get_translations(self.hass, language, "common", [DOMAIN])
        if language != "en":
            english = await async_get_translations(self.hass, "en", "common", [DOMAIN])
            texts = {**english, **texts}
        self._texts = {
            key.removeprefix(prefix): value
            for key, value in texts.items()
            if key.startswith(prefix)
        }

    def text(self, key: str, **placeholders: Any) -> str:
        """Return a translated message with placeholders filled in."""
        template = self._texts.get(key, key)
        try:
            return template.format(**placeholders)
        except (KeyError, IndexError, ValueError):
            return template

    # ------------------------------------------------------------------
    # Checks

    @callback
    def async_check(self, chore_ids: Iterable[str]) -> None:
        """Send whatever is due for these chores (called after every change)."""
        ids = [cid for cid in chore_ids if self.manager.has_chore(cid)]
        if ids:
            self.hass.async_create_task(
                self._async_check(ids), f"{DOMAIN} notify check", eager_start=True
            )

    @callback
    def async_check_all(self) -> None:
        """Check every chore (quiet hours ended, someone came home, startup)."""
        self.async_check(self.manager.chore_ids)

    async def _async_check(self, chore_ids: list[str]) -> None:
        now = dt_util.utcnow()
        quiet_end = quiet_hours_end(
            now, self.settings.quiet_start, self.settings.quiet_end
        )
        pending: dict[Trigger, list[str]] = {}
        for chore_id in chore_ids:
            if not self.manager.has_chore(chore_id):
                continue
            chore = self.manager.chore(chore_id)
            self._reset_cycle(chore_id)
            trigger = self._due_trigger(chore, now)
            self._schedule_reminder(chore, now)
            if trigger is None:
                continue
            if quiet_end and chore.priority is not Priority.HIGH:
                self._schedule_quiet_end(quiet_end)
                continue
            pending.setdefault(trigger, []).append(chore_id)
        for trigger, ids in pending.items():
            for chore_id in await self._send_trigger(trigger, ids, now):
                if self.manager.has_chore(chore_id):
                    # Arm the next reminder, or the escalation it just unlocked.
                    self._schedule_reminder(
                        self.manager.chore(chore_id), now, after_send=True
                    )

    def _cycle_key(self, chore_id: str) -> str:
        due = self.manager.evaluation(chore_id).due
        if due is None:
            # A usage-only chore below its limit: one cycle per completion.
            return f"cycle:{self.manager.state(chore_id).cycle_start.isoformat()}"
        return f"cycle:{due.isoformat()}"

    def _reset_cycle(self, chore_id: str) -> None:
        """Forget what was sent once the chore moved to a new due date."""
        state = self.manager.state(chore_id)
        key = self._cycle_key(chore_id)
        if not state.notified or state.notified[0] != key:
            state.notified = [key]
            state.last_notified = None

    def _sent(self, chore_id: str) -> list[str]:
        return self.manager.state(chore_id).notified

    def overdue_count(self, chore_id: str) -> int:
        """Return how many overdue reminders went out this cycle."""
        return sum(1 for s in self._sent(chore_id) if s.startswith("overdue:"))

    def _due_trigger(self, chore: Chore, now: datetime) -> Trigger | None:
        """Return the trigger that should go out now for a chore, if any."""
        settings = chore.notifications
        if not settings.enabled or self.manager.household_paused:
            return None
        ev = self.manager.evaluation(chore.id)
        sent = self._sent(chore.id)
        status = ev.status
        if status in QUIET_STATUSES:
            return None
        if status is Status.OVERDUE:
            if not settings.overdue:
                return None
            count = self.overdue_count(chore.id)
            if count == 0:
                return Trigger.OVERDUE
            last = self.manager.state(chore.id).last_notified
            if (
                count < settings.overdue_max
                and settings.overdue_repeat
                and last is not None
                and now >= last + settings.overdue_repeat
            ):
                return Trigger.OVERDUE
            if (
                settings.escalate_after
                and count >= settings.escalate_after
                and Trigger.ESCALATION.value not in sent
            ):
                return Trigger.ESCALATION
            return None
        if status is Status.DUE:
            if settings.due and Trigger.DUE.value not in sent:
                return Trigger.DUE
            return None
        if status is Status.DUE_SOON:
            if settings.due_soon and Trigger.DUE_SOON.value not in sent:
                return Trigger.DUE_SOON
            return None
        if (
            status is Status.ON_TRACK
            and settings.window_open
            and chore.end is not None
            and Trigger.WINDOW_OPEN.value not in sent
        ):
            return Trigger.WINDOW_OPEN
        return None

    def _mark(self, chore_id: str, trigger: Trigger, now: datetime) -> None:
        state = self.manager.state(chore_id)
        if trigger is Trigger.OVERDUE:
            state.notified.append(f"overdue:{self.overdue_count(chore_id) + 1}")
            state.last_notified = now
        else:
            state.notified.append(trigger.value)
            if trigger is Trigger.DUE:
                state.notified.append(Trigger.DUE_SOON.value)
                state.last_notified = now
        self.manager.async_delay_save()

    def _schedule_reminder(
        self, chore: Chore, now: datetime, *, after_send: bool = False
    ) -> None:
        """Wake up for the next overdue reminder.

        Right after a reminder went out (`after_send`), also wake up straight
        away when it unlocked the escalation. The chore manager's own timer
        can't be relied on for either: it stops once the ring is full.
        """
        if unsub := self._timers.pop(chore.id, None):
            unsub()
        settings = chore.notifications
        if (
            not settings.enabled
            or not settings.overdue
            or self.manager.evaluation(chore.id).status is not Status.OVERDUE
        ):
            return
        last = self.manager.state(chore.id).last_notified
        count = self.overdue_count(chore.id)
        when: datetime | None = None
        if (
            last is not None
            and settings.overdue_repeat
            and count < settings.overdue_max
        ):
            when = last + settings.overdue_repeat
        if (
            after_send
            and settings.escalate_after
            and count >= settings.escalate_after
            and Trigger.ESCALATION.value not in self._sent(chore.id)
        ):
            when = now
        if when is None:
            return
        when = max(when, now + timedelta(seconds=1))

        @callback
        def fire(_: datetime) -> None:
            self._timers.pop(chore.id, None)
            self.async_check([chore.id])

        self._timers[chore.id] = async_track_point_in_time(self.hass, fire, when)

    def _schedule_quiet_end(self, when: datetime) -> None:
        if self._quiet_timer is not None:
            return

        @callback
        def fire(_: datetime) -> None:
            self._quiet_timer = None
            self.async_check_all()

        self._quiet_timer = async_track_point_in_time(self.hass, fire, when)

    # ------------------------------------------------------------------
    # Sending

    async def _send_trigger(
        self, trigger: Trigger, chore_ids: list[str], now: datetime
    ) -> list[str]:
        """Send one trigger for some chores, grouping those that share targets.

        Returns the chores it was sent for. Each is marked as sent before the
        message goes out, so a check running while this one waits on a notify
        service can't send it a second time.
        """
        if trigger in (Trigger.DUE, Trigger.DUE_SOON):
            chore_ids = self._with_upcoming(trigger, chore_ids, now)
        by_targets: dict[tuple[str, ...], list[str]] = {}
        for chore_id in chore_ids:
            chore = self.manager.chore(chore_id)
            targets = (
                self.targets_for(chore, chore.notifications.escalation_targets)
                if trigger is Trigger.ESCALATION
                else self.targets_for(chore)
            )
            by_targets.setdefault(tuple(sorted(targets)), []).append(chore_id)
        deliveries: list[tuple[list[str], Resolved]] = []
        for targets, ids in by_targets.items():
            resolved = self.resolve(list(targets))
            if self.settings.home_only and not resolved and targets:
                # Nobody home: hold until someone arrives.
                continue
            for chore_id in ids:
                self._mark(chore_id, trigger, now)
            deliveries.append((ids, resolved))
        sent: list[str] = []
        for ids, resolved in deliveries:
            if len(ids) == 1:
                await self._send_one(trigger, ids[0], resolved, now)
            else:
                await self._send_group(trigger, ids, resolved)
            sent.extend(ids)
        return sent

    def _with_upcoming(
        self, trigger: Trigger, chore_ids: list[str], now: datetime
    ) -> list[str]:
        """Add chores reaching the same trigger within the grouping window."""
        ids = list(chore_ids)
        horizon = now + GROUP_WINDOW
        for chore_id in self.manager.chore_ids:
            if chore_id in ids:
                continue
            chore = self.manager.chore(chore_id)
            settings = chore.notifications
            if not settings.enabled or not getattr(settings, trigger.value):
                continue
            self._reset_cycle(chore_id)
            if trigger.value in self._sent(chore_id):
                continue
            ev = self.manager.evaluation(chore_id)
            if trigger is Trigger.DUE and ev.status in (
                Status.ON_TRACK,
                Status.DUE_SOON,
            ):
                crossing = ev.due
            elif trigger is Trigger.DUE_SOON and ev.status is Status.ON_TRACK:
                crossing = ev.next_change
            else:
                continue
            if crossing is not None and crossing <= horizon:
                ids.append(chore_id)
        return ids

    def targets_for(
        self,
        chore: Chore,
        targets: list[str] | None = None,
        *,
        everyone: bool = False,
    ) -> list[str]:
        """Return a chore's targets with "assignee" replaced by real people.

        Without targets of its own, a chore with assignees notifies its
        assignee, and any other chore the household default targets.
        `everyone` expands "assignee" to all assignees, for clearing phones
        after the rotation has moved on.
        """
        if targets is None:
            targets = chore.notifications.targets or (
                [ASSIGNEE] if chore.assignees else self.settings.default_targets
            )
        out: list[str] = []
        for target in targets:
            if target != ASSIGNEE:
                out.append(target)
            elif everyone:
                out.extend(chore.assignees)
            else:
                out.extend(self.manager.responsible(chore.id))
        return list(dict.fromkeys(out))

    def assignee_name(self, chore: Chore) -> str:
        """Return the friendly names of who is responsible now."""
        people = self.manager.responsible(chore.id)
        return ", ".join(self.manager.person_name(p) for p in people)

    def _placeholders(self, chore: Chore) -> dict[str, Any]:
        ev = self.manager.evaluation(chore.id)
        area = None
        if chore.area_id:
            entry = ar.async_get(self.hass).async_get_area(chore.area_id)
            area = entry.name if entry else chore.area_id
        days_overdue = max(-(ev.days_until_due or 0), 0)
        return {
            "name": chore.name,
            "emoji": chore.emoji or "",
            "area": area or "",
            "days": days_overdue,
            "days_overdue": days_overdue,
            "days_until_due": ev.days_until_due,
            "due": dt_util.as_local(ev.due).strftime("%H:%M") if ev.due else "",
            "assignee": self.assignee_name(chore),
        }

    def message(self, trigger: Trigger, chore: Chore) -> str:
        """Return the message for a trigger: the chore's template or the default."""
        values = self._placeholders(chore)
        if template := chore.notifications.templates.get(trigger.value):
            variables = {
                "chore": {
                    "id": chore.id,
                    "name": chore.name,
                    "emoji": chore.emoji or "",
                    "area": values["area"],
                    "notes": chore.notes or "",
                    "priority": chore.priority.value,
                },
                "days_overdue": values["days_overdue"],
                "days_until_due": values["days_until_due"],
                "assignee": values["assignee"],
                "area": values["area"],
            }
            try:
                return Template(template, self.hass).async_render(
                    variables, parse_result=False
                )
            except TemplateError as err:
                _LOGGER.warning("Template for %s failed: %s", chore.name, err)
        key = trigger.value
        if trigger is Trigger.OVERDUE and values["days"] in (0, 1):
            key = ("overdue_today", "overdue_one")[values["days"]]
        return self.text(key, **values)

    def _actions(self, chore: Chore) -> list[dict[str, str]]:
        actions = [
            {"action": f"{ACTION_PREFIX}_DONE_{chore.id}", "title": self.text("done")},
            {
                "action": f"{ACTION_PREFIX}_SNOOZE_1H_{chore.id}",
                "title": self.text("snooze_1h"),
            },
            {
                "action": f"{ACTION_PREFIX}_TOMORROW_{chore.id}",
                "title": self.text("tomorrow"),
            },
        ]
        if chore.is_repeating:
            actions.append(
                {
                    "action": f"{ACTION_PREFIX}_SKIP_{chore.id}",
                    "title": self.text("skip"),
                }
            )
        return actions

    async def _send_one(
        self, trigger: Trigger, chore_id: str, resolved: Resolved, now: datetime
    ) -> None:
        chore = self.manager.chore(chore_id)
        message = self.message(trigger, chore)
        title = chore.title
        data: dict[str, Any] = {"tag": chore.id, "group": DOMAIN}
        if trigger is not Trigger.WINDOW_OPEN:
            data["actions"] = self._actions(chore)
        if chore.priority is Priority.HIGH:
            data["push"] = {"interruption-level": "time-sensitive"}
            data["ttl"] = 0
            data["priority"] = "high"
        await self._deliver(resolved, title, message, data, notification_id=chore.id)

    async def _send_group(
        self, trigger: Trigger, chore_ids: list[str], resolved: Resolved
    ) -> None:
        chores = [self.manager.chore(cid) for cid in chore_ids]
        names = ", ".join(c.title for c in chores)
        message = self.text(f"group_{trigger.value}", count=len(chores), names=names)
        data = {"tag": GROUP_TAG, "group": DOMAIN}
        await self._deliver(
            resolved, self.text("title"), message, data, notification_id=GROUP_TAG
        )

    async def _deliver(
        self,
        resolved: Resolved,
        title: str,
        message: str,
        data: dict[str, Any],
        *,
        notification_id: str,
    ) -> None:
        """Send to every resolved target, or as a persistent notification."""
        if not resolved:
            persistent_notification.async_create(
                self.hass,
                message,
                title=title,
                notification_id=f"{DOMAIN}_{notification_id}",
            )
            return
        for service in sorted(resolved.mobile | resolved.services):
            await self._call(
                "notify",
                service,
                {"title": title, "message": message, "data": data},
            )
        if resolved.entities:
            await self._call(
                "notify",
                "send_message",
                {
                    "entity_id": sorted(resolved.entities),
                    "title": title,
                    "message": message,
                },
            )

    async def _call(self, domain: str, service: str, data: dict[str, Any]) -> None:
        try:
            await self.hass.services.async_call(domain, service, data, blocking=True)
        except HomeAssistantError as err:
            _LOGGER.warning("Sending %s.%s failed: %s", domain, service, err)
        except Exception:
            # Notify services are other integrations' code and can raise
            # anything; one failing must not stop the rest or the completion.
            _LOGGER.exception("Sending %s.%s failed", domain, service)

    # ------------------------------------------------------------------
    # Target resolution

    def resolve(self, targets: Iterable[str], *, away_too: bool = False) -> Resolved:
        """Turn persons, notify entities and notify services into deliveries.

        `away_too` includes people who are out even when only those at home
        are notified, for clearing what reached them before they left.
        """
        out = Resolved()
        for target in targets:
            if target.startswith("person."):
                if self.settings.home_only and not away_too:
                    state = self.hass.states.get(target)
                    if state is None or state.state != STATE_HOME:
                        continue
                out.mobile |= self.person_services(target)
            elif target.startswith("notify."):
                name = target.removeprefix("notify.")
                if self.hass.states.get(target) is not None:
                    out.entities.add(target)
                elif name.startswith("mobile_app_"):
                    out.mobile.add(name)
                else:
                    out.services.add(name)
        return out

    def person_services(self, person: str) -> set[str]:
        """Return the Companion app notify services of a person's phones."""
        state = self.hass.states.get(person)
        if state is None:
            return set()
        entities = er.async_get(self.hass)
        devices = dr.async_get(self.hass)
        services: set[str] = set()
        for tracker in state.attributes.get("device_trackers", []):
            entry = entities.async_get(tracker)
            if entry is None or entry.platform != "mobile_app" or not entry.device_id:
                continue
            device = devices.async_get(entry.device_id)
            if device and device.name:
                services.add(f"mobile_app_{slugify(device.name)}")
        return services

    @callback
    def async_update_watched(self) -> None:
        """Follow arrivals of every person a notification may wait for.

        Called on setup and whenever chores change, so a person who becomes a
        target or assignee later is watched too.
        """
        persons = self._watched_persons() if self.settings.home_only else []
        if persons == self._watched:
            return
        if self._person_unsub:
            self._person_unsub()
            self._person_unsub = None
        self._watched = persons
        if persons:
            self._person_unsub = async_track_state_change_event(
                self.hass, persons, self._handle_person
            )

    def _watched_persons(self) -> list[str]:
        targets = {*self.settings.default_targets, *self.manager.people()}
        for chore_id in self.manager.chore_ids:
            settings = self.manager.chore(chore_id).notifications
            targets.update(settings.targets, settings.escalation_targets)
        return sorted(t for t in targets if t.startswith("person."))

    @callback
    def _handle_person(self, event: Event[EventStateChangedData]) -> None:
        new = event.data["new_state"]
        if new is not None and new.state == STATE_HOME:
            self.async_check_all()

    # ------------------------------------------------------------------
    # Completion and phone buttons

    async def async_completed(self, chore_id: str, completion: Completion) -> None:
        """Clear the chore's notifications and tell others if asked to."""
        if not self.manager.has_chore(chore_id):
            return
        chore = self.manager.chore(chore_id)
        settings = chore.notifications
        persistent_notification.async_dismiss(self.hass, f"{DOMAIN}_{chore_id}")
        if not settings.enabled:
            return
        targets = self.targets_for(chore, everyone=True) + self.targets_for(
            chore, settings.escalation_targets, everyone=True
        )
        resolved = self.resolve(targets, away_too=True)
        for service in sorted(resolved.mobile):
            await self._call(
                "notify",
                service,
                {"message": "clear_notification", "data": {"tag": chore.id}},
            )
        if settings.completed_by_other and completion.completed_by:
            others = [
                t
                for t in self.targets_for(chore, everyone=True)
                if t != completion.completed_by
            ]
            who = self.manager.person_name(completion.completed_by)
            others_resolved = self.resolve(others)
            if others_resolved:
                await self._deliver(
                    others_resolved,
                    chore.title,
                    self.text("completed", person=who, name=chore.name),
                    {"tag": f"{chore.id}_done", "group": DOMAIN},
                    notification_id=f"{chore.id}_done",
                )

    async def _handle_action(self, event: Event) -> None:
        """Handle a tapped Companion app button."""
        action = str(event.data.get("action", ""))
        if not action.startswith(f"{ACTION_PREFIX}_"):
            return
        rest = action.removeprefix(f"{ACTION_PREFIX}_")
        for name in ACTIONS:
            if rest.startswith(f"{name}_"):
                chore_id = rest.removeprefix(f"{name}_")
                break
        else:
            return
        if not self.manager.has_chore(chore_id):
            return
        context = event.context
        person = self.manager.person_for_context(context)
        self.hass.bus.async_fire(
            EVENT_NOTIFICATION_ACTION,
            {"chore_id": chore_id, "action": name.lower(), "person": person},
            context=context,
        )
        try:
            if name == "DONE":
                await self.manager.async_complete(
                    chore_id, source=Source.NOTIFICATION, context=context
                )
            elif name == "SNOOZE_1H":
                await self.manager.async_snooze(
                    chore_id, duration=timedelta(hours=1), context=context
                )
            elif name == "TOMORROW":
                local = dt_util.now()
                tomorrow = (local + timedelta(days=1)).date()
                await self.manager.async_snooze(
                    chore_id,
                    until=self.manager.at_default_time(tomorrow),
                    context=context,
                )
            else:
                await self.manager.async_skip(chore_id, context=context)
        except HomeAssistantError as err:
            _LOGGER.info(
                "Notification action %s for %s failed: %s", name, chore_id, err
            )

    # ------------------------------------------------------------------
    # Digest and weekly summary

    def digest_message(self) -> str | None:
        """Return the daily digest text, or None when nothing needs doing."""
        counts = self.manager.counts()
        overdue = counts["overdue"]
        today = [c for c in counts["due_today"] if c not in overdue]
        if not overdue and not today:
            return None
        names = ", ".join(self.manager.chore(cid).title for cid in [*overdue, *today])
        return self.text(
            "digest", overdue=len(overdue), due_today=len(today), names=names
        )

    async def _handle_digest(self, _: datetime) -> None:
        if self.manager.household_paused:
            return
        # A chore timer due at the same instant may not have fired yet.
        self.manager.async_refresh_all()
        if (message := self.digest_message()) is None:
            return
        targets = self.settings.digest_targets or self.settings.default_targets
        await self._deliver(
            self.resolve(targets),
            self.text("digest_title"),
            message,
            {"tag": f"{DOMAIN}_digest", "group": DOMAIN},
            notification_id="digest",
        )
        await self.async_speak(f"{self.text('digest_title')}. {message}")

    async def async_speak(self, message: str) -> None:
        """Read a message aloud on the digest speakers.

        Assist satellites announce it themselves; media players get it through
        the chosen text-to-speech engine (or the first one set up).
        """
        speakers = self.settings.digest_speakers
        satellites = [s for s in speakers if s.startswith("assist_satellite.")]
        players = [s for s in speakers if s.startswith("media_player.")]
        if satellites:
            await self._call(
                "assist_satellite",
                "announce",
                {"entity_id": satellites, "message": message},
            )
        if not players:
            return
        engine = self.settings.tts_engine or next(
            iter(sorted(self.hass.states.async_entity_ids("tts"))), None
        )
        if engine is None:
            _LOGGER.warning("No text-to-speech engine to read the chore digest")
            return
        await self._call(
            "tts",
            "speak",
            {
                "entity_id": engine,
                "media_player_entity_id": players,
                "message": message,
            },
        )

    def weekly_message(self, now: datetime) -> str:
        """Return the weekly summary: completions per person and what slipped."""
        since = now - timedelta(days=7)
        per_person: dict[str, int] = {}
        late = 0
        total = 0
        for chore_id in self.manager.chore_ids:
            for completion in self.manager.completions(chore_id):
                if completion.completed_at < since:
                    continue
                total += 1
                if completion.was_overdue_by > 0:
                    late += 1
                who = (
                    self.manager.person_name(completion.completed_by)
                    if completion.completed_by
                    else self.text("someone")
                )
                per_person[who] = per_person.get(who, 0) + 1
        people = ", ".join(
            f"{who} {count}"
            for who, count in sorted(per_person.items(), key=lambda kv: -kv[1])
        )
        overdue = len(self.manager.counts()["overdue"])
        return self.text(
            "weekly",
            total=total,
            people=people or "-",
            late=late,
            overdue=overdue,
        )

    async def _handle_weekly(self, now: datetime) -> None:
        if self.manager.household_paused:
            return
        if dt_util.as_local(now).weekday() != 6:  # Sunday
            return
        targets = self.settings.digest_targets or self.settings.default_targets
        await self._deliver(
            self.resolve(targets),
            self.text("weekly_title"),
            self.weekly_message(dt_util.as_utc(now)),
            {"tag": f"{DOMAIN}_weekly", "group": DOMAIN},
            notification_id="weekly",
        )
