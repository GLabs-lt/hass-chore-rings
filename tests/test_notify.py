"""Tests for the notification engine."""

from __future__ import annotations

import asyncio
from datetime import datetime, time, timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import Context, HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.chore_rings.const import (
    CONF_DEFAULT_TARGETS,
    CONF_DIGEST_SPEAKERS,
    CONF_DIGEST_TIME,
    CONF_HOME_ONLY,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_WEEKLY_SUMMARY,
    DOMAIN,
    EVENT_NOTIFICATION_ACTION,
)
from custom_components.chore_rings.notify import in_quiet_hours, quiet_hours_end

from .conftest import create

PHONE = "notify.mobile_app_anna_phone"
# 12:00 local in Vilnius, well outside the default quiet hours.
NOON = "2026-12-01 12:00:00+02:00"


@pytest.fixture
def entry_options() -> dict:
    """No quiet hours unless a test sets them."""
    return {CONF_QUIET_START: "00:00:00", CONF_QUIET_END: "00:00:00"}


@pytest.fixture
def phone(hass: HomeAssistant) -> list[ServiceCall]:
    """Capture calls to Anna's Companion app notify service."""
    return async_mock_service(hass, "notify", "mobile_app_anna_phone")


async def tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, delta) -> None:
    freezer.tick(delta)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def chore(hass: HomeAssistant, name: str = "Bins", **notifications) -> str:
    created = await create(
        hass,
        name=name,
        due_after=2,
        due_unit="hour",
        grace_period={"minutes": 30},
        emoji="🗑️",
        notifications={"enabled": True, "targets": [PHONE], **notifications},
    )
    return created["chore_id"]


def anna_phone(hass: HomeAssistant) -> None:
    """Register the phone that person.anna's device tracker belongs to."""
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=MockConfigEntry(domain="mobile_app").add_to_hass(hass)
        or hass.config_entries.async_entries("mobile_app")[0].entry_id,
        identifiers={("mobile_app", "anna")},
        name="Anna phone",
    )
    er.async_get(hass).async_get_or_create(
        "device_tracker",
        "mobile_app",
        "anna",
        suggested_object_id="anna_phone",
        device_id=device.id,
    )


def anna_is(hass: HomeAssistant, state: str) -> None:
    hass.states.async_set(
        "person.anna", state, {"device_trackers": ["device_tracker.anna_phone"]}
    )


def messages(calls: list[ServiceCall]) -> list[str]:
    return [c.data["message"] for c in calls]


# --- quiet hours maths --------------------------------------------------


def test_quiet_hours_span_midnight() -> None:
    assert in_quiet_hours(time(23), time(22), time(7))
    assert in_quiet_hours(time(6, 59), time(22), time(7))
    assert not in_quiet_hours(time(7), time(22), time(7))
    assert in_quiet_hours(time(13), time(12), time(14))
    assert not in_quiet_hours(time(13), time(12), time(12))
    assert not in_quiet_hours(time(13), None, None)


# --- triggers ---------------------------------------------------------------


async def test_off_by_default(hass, entry, freezer, phone) -> None:
    freezer.move_to(NOON)
    await create(hass, name="Bins", due_after=1, due_unit="hour")
    await tick(hass, freezer, timedelta(hours=5))
    assert phone == []


async def test_due_then_overdue_reminders_and_escalation(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory, phone
) -> None:
    freezer.move_to(NOON)
    boss = async_mock_service(hass, "notify", "family")
    chore_id = await chore(
        hass,
        overdue_repeat={"hours": 1},
        overdue_max=3,
        escalate_after=2,
        escalation_targets=["notify.family"],
    )
    await hass.services.async_call(
        DOMAIN,
        "update_chore",
        {"chore_id": chore_id, "grace_period": {"minutes": 30}},
        blocking=True,
    )
    await tick(hass, freezer, timedelta(hours=2, seconds=5))
    assert messages(phone) == ["Time to: Bins"]
    data = phone[0].data["data"]
    assert data["tag"] == chore_id
    assert [a["title"] for a in data["actions"]] == [
        "Done",
        "Snooze 1h",
        "Tomorrow",
        "Skip",
    ]
    assert phone[0].data["title"] == "🗑️ Bins"
    # Nothing new while still due.
    await tick(hass, freezer, timedelta(minutes=15))
    assert len(phone) == 1
    # Overdue after the grace period, then hourly up to three reminders.
    await tick(hass, freezer, timedelta(minutes=16))
    assert messages(phone)[-1] == "Bins is overdue"
    for _ in range(4):
        await tick(hass, freezer, timedelta(hours=1, seconds=1))
    assert len(phone) == 4  # due + 3 overdue
    assert messages(boss) == ["Bins is still not done"]


async def test_due_soon_when_enabled(hass, entry, freezer, phone) -> None:
    freezer.move_to(NOON)
    await chore(hass, due_soon=True)
    await tick(hass, freezer, timedelta(hours=1, minutes=37))
    assert messages(phone) == ["Bins is due soon (14:00)"]


async def test_window_open_for_end_date(hass, entry, freezer, phone) -> None:
    freezer.move_to(NOON)
    await create(
        hass,
        name="Insurance",
        type="end_date",
        start="2026-12-02T10:00:00+02:00",
        end="2026-12-15T10:00:00+02:00",
        notifications={"enabled": True, "targets": [PHONE], "window_open": True},
    )
    assert phone == []
    await tick(hass, freezer, timedelta(hours=22, minutes=1))
    assert messages(phone) == ["Insurance can be done from now on"]
    assert "actions" not in phone[0].data["data"]


async def test_template_override(hass, entry, freezer, phone) -> None:
    freezer.move_to(NOON)
    await chore(hass, templates={"due": "{{ chore.emoji }} out they go, {{ area }}!"})
    await tick(hass, freezer, timedelta(hours=2, seconds=5))
    assert messages(phone) == ["🗑️ out they go, !"]


async def test_persistent_fallback_without_targets(hass, entry, freezer) -> None:
    freezer.move_to(NOON)
    chore_id = (
        await create(
            hass,
            name="Bins",
            due_after=1,
            due_unit="hour",
            notifications={"enabled": True},
        )
    )["chore_id"]
    await tick(hass, freezer, timedelta(hours=1, seconds=5))
    notifications = hass.data["persistent_notification"]
    assert f"{DOMAIN}_{chore_id}" in notifications
    await hass.services.async_call(
        DOMAIN, "complete", {"chore_id": chore_id}, blocking=True
    )
    await hass.async_block_till_done()
    assert f"{DOMAIN}_{chore_id}" not in notifications


async def test_grouped_when_due_together(hass, entry, freezer, phone) -> None:
    freezer.move_to(NOON)
    await chore(hass, "Bins")
    await tick(hass, freezer, timedelta(minutes=10))
    await chore(hass, "Recycling")
    await tick(hass, freezer, timedelta(hours=1, minutes=50, seconds=5))
    assert messages(phone) == ["2 chores are due: 🗑️ Bins, 🗑️ Recycling"]
    await tick(hass, freezer, timedelta(minutes=11))
    assert len(phone) == 1


async def test_switch_mutes(hass, entry, freezer, phone) -> None:
    freezer.move_to(NOON)
    await chore(hass)
    switch = "switch.bins_notifications"
    assert hass.states.get(switch).state == "on"
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": switch}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get(switch).state == "off"
    await tick(hass, freezer, timedelta(hours=3))
    assert phone == []


# --- quiet hours and presence ---------------------------------------------------


@pytest.mark.parametrize(
    "entry_options", [{CONF_QUIET_START: "22:00:00", CONF_QUIET_END: "07:00:00"}]
)
async def test_quiet_hours_hold_until_morning(hass, entry, freezer, phone) -> None:
    freezer.move_to("2026-12-01 21:00:00+02:00")
    await chore(hass)
    await tick(hass, freezer, timedelta(hours=2, seconds=5))
    assert phone == []
    await tick(hass, freezer, timedelta(hours=8))
    assert len(phone) == 1
    assert messages(phone) == ["Bins is 1 day overdue"]


@pytest.mark.parametrize(
    "entry_options", [{CONF_QUIET_START: "22:00:00", CONF_QUIET_END: "07:00:00"}]
)
async def test_high_priority_bypasses_quiet_hours(hass, entry, freezer, phone) -> None:
    freezer.move_to("2026-12-01 21:00:00+02:00")
    chore_id = await chore(hass)
    await hass.services.async_call(
        DOMAIN,
        "update_chore",
        {"chore_id": chore_id, "priority": "high"},
        blocking=True,
    )
    await tick(hass, freezer, timedelta(hours=2, seconds=5))
    assert len(phone) == 1
    assert phone[0].data["data"]["push"] == {"interruption-level": "time-sensitive"}


@pytest.mark.parametrize(
    "entry_options",
    [{CONF_QUIET_START: "00:00:00", CONF_QUIET_END: "00:00:00", CONF_HOME_ONLY: True}],
)
async def test_home_only_waits_for_arrival(
    hass: HomeAssistant, entry, freezer, phone
) -> None:
    freezer.move_to(NOON)
    anna_phone(hass)
    anna_is(hass, "not_home")
    await create(
        hass,
        name="Bins",
        due_after=1,
        due_unit="hour",
        grace_period={"minutes": 30},
        notifications={"enabled": True, "targets": ["person.anna"]},
    )
    # person.anna became a target after setup and is watched straight away.
    await tick(hass, freezer, timedelta(hours=1, seconds=5))
    assert phone == []
    anna_is(hass, "home")
    await hass.async_block_till_done()
    assert messages(phone) == ["Time to: Bins"]


HOME_ONLY = {
    CONF_QUIET_START: "00:00:00",
    CONF_QUIET_END: "00:00:00",
    CONF_HOME_ONLY: True,
}


@pytest.mark.parametrize("entry_options", [HOME_ONLY])
async def test_home_only_escalation_waits_for_arrival(
    hass: HomeAssistant, entry, freezer, phone
) -> None:
    freezer.move_to(NOON)
    async_mock_service(hass, "notify", "family")
    anna_phone(hass)
    anna_is(hass, "not_home")
    await chore(
        hass,
        targets=["notify.family"],
        due=False,
        escalate_after=1,
        escalation_targets=["person.anna"],
    )
    await tick(hass, freezer, timedelta(hours=2, minutes=31))
    await tick(hass, freezer, timedelta(seconds=5))
    assert phone == []
    anna_is(hass, "home")
    await hass.async_block_till_done()
    assert len(phone) == 1


@pytest.mark.parametrize("entry_options", [HOME_ONLY])
async def test_home_only_waits_for_reassigned_person(
    hass: HomeAssistant, entry, freezer, phone
) -> None:
    freezer.move_to(NOON)
    anna_phone(hass)
    anna_is(hass, "not_home")
    hass.states.async_set("person.ben", "not_home")
    created = await create(
        hass,
        name="Bins",
        due_after=1,
        due_unit="hour",
        grace_period={"minutes": 30},
        assignees=["person.ben"],
        notifications={"enabled": True},
    )
    await hass.services.async_call(
        DOMAIN,
        "reassign",
        {"chore_id": created["chore_id"], "person": "person.anna"},
        blocking=True,
    )
    await tick(hass, freezer, timedelta(hours=1, seconds=5))
    anna_is(hass, "home")
    await hass.async_block_till_done()
    assert messages(phone) == ["Time to: Bins"]


@pytest.mark.parametrize("entry_options", [HOME_ONLY])
async def test_home_only_still_clears_phones_that_left(
    hass: HomeAssistant, entry, freezer, phone
) -> None:
    freezer.move_to(NOON)
    anna_phone(hass)
    anna_is(hass, "home")
    chore_id = await chore(hass, targets=["person.anna"])
    await tick(hass, freezer, timedelta(hours=2, seconds=5))
    assert messages(phone) == ["Time to: Bins"]
    anna_is(hass, "not_home")
    await hass.services.async_call(
        DOMAIN, "complete", {"chore_id": chore_id}, blocking=True
    )
    await hass.async_block_till_done()
    assert messages(phone)[1:] == ["clear_notification"]


async def test_failing_notify_service_does_not_fail_the_completion(
    hass: HomeAssistant, entry, freezer, caplog
) -> None:
    freezer.move_to(NOON)

    async def broken(call: ServiceCall) -> None:
        raise TimeoutError("push server")

    hass.services.async_register("notify", "mobile_app_anna_phone", broken)
    chore_id = await chore(hass)
    await hass.services.async_call(
        DOMAIN, "complete", {"chore_id": chore_id}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bins_status").attributes["last_completed"]
    assert "notify.mobile_app_anna_phone" in caplog.text


# --- completion and buttons ------------------------------------------------------


async def test_completion_clears_and_tells_others(
    hass: HomeAssistant, entry, freezer, phone, hass_admin_user
) -> None:
    freezer.move_to(NOON)
    hass.states.async_set(
        "person.ben", "home", {"user_id": hass_admin_user.id, "friendly_name": "Ben"}
    )
    chore_id = await chore(hass, completed_by_other=True)
    await hass.services.async_call(
        DOMAIN,
        "complete",
        {"chore_id": chore_id},
        blocking=True,
        context=Context(user_id=hass_admin_user.id),
    )
    await hass.async_block_till_done()
    assert messages(phone) == ["clear_notification", "Ben completed Bins"]
    assert phone[0].data["data"] == {"tag": chore_id}


@pytest.mark.parametrize(
    ("button", "check"),
    [
        ("DONE", lambda s: s.attributes["last_completed"] is not None),
        ("SNOOZE_1H", lambda s: s.state == "snoozed"),
        (
            "TOMORROW",
            lambda s: s.attributes["snoozed_until"].endswith("07:00:00+00:00"),
        ),
        ("SKIP", lambda s: s.attributes["last_completed"] is None),
    ],
)
async def test_phone_buttons(
    hass: HomeAssistant, entry, freezer, phone, hass_admin_user, button, check
) -> None:
    freezer.move_to(NOON)
    hass.states.async_set("person.anna", "home", {"user_id": hass_admin_user.id})
    events = async_capture_events(hass, EVENT_NOTIFICATION_ACTION)
    completed = async_capture_events(hass, f"{DOMAIN}_completed")
    chore_id = await chore(hass)
    hass.bus.async_fire(
        "mobile_app_notification_action",
        {"action": f"CHORE_RINGS_{button}_{chore_id}"},
        context=Context(user_id=hass_admin_user.id),
    )
    await hass.async_block_till_done()
    assert events[0].data == {
        "chore_id": chore_id,
        "action": button.lower(),
        "person": "person.anna",
    }
    assert check(hass.states.get("sensor.bins_status"))
    if button == "DONE":
        assert completed[0].data["source"] == "notification"
        assert completed[0].data["completed_by"] == "person.anna"


async def test_unrelated_actions_ignored(hass, entry, phone) -> None:
    events = async_capture_events(hass, EVENT_NOTIFICATION_ACTION)
    hass.bus.async_fire("mobile_app_notification_action", {"action": "OTHER"})
    hass.bus.async_fire(
        "mobile_app_notification_action", {"action": "CHORE_RINGS_DONE_missing"}
    )
    await hass.async_block_till_done()
    assert events == []


# --- digest and weekly summary ------------------------------------------------------


@pytest.mark.parametrize(
    "entry_options",
    [
        {
            CONF_QUIET_START: "00:00:00",
            CONF_QUIET_END: "00:00:00",
            CONF_DIGEST_TIME: "08:00:00",
            CONF_WEEKLY_SUMMARY: True,
            CONF_DEFAULT_TARGETS: [PHONE],
        }
    ],
)
async def test_digest_and_weekly(hass: HomeAssistant, entry, freezer, phone) -> None:
    freezer.move_to("2026-12-05 07:00:00+02:00")  # a Saturday
    # Re-arm the daily timers from the frozen clock.
    assert await hass.config_entries.async_reload(entry.entry_id)
    late = await create(hass, name="Bins", due_after=1, due_unit="hour")
    await create(hass, name="Plants", due_after=10, due_unit="hour")
    await tick(hass, freezer, timedelta(hours=1, minutes=1))
    assert messages(phone) == ["1 overdue, 1 due today: Bins, Plants"]
    assert phone[0].data["title"] == "Chores today"
    await hass.services.async_call(
        DOMAIN, "complete", {"chore_id": late["chore_id"]}, blocking=True
    )
    # One timer at a time: timers that are due in the same step fire in no
    # particular order.
    await tick(hass, freezer, timedelta(hours=10))  # Saturday 18:01
    assert len(phone) == 1
    await tick(hass, freezer, timedelta(hours=14))  # Sunday 08:01
    assert [c.data["title"] for c in phone] == ["Chores today"] * 2
    await tick(hass, freezer, timedelta(hours=10))  # Sunday 18:01
    assert len(phone) == 3
    assert phone[-1].data["title"] == "Chores this week"
    assert messages(phone)[-1].startswith("1 completions (Someone 1). 1 done late")


@pytest.mark.parametrize(
    "entry_options",
    [
        {
            CONF_QUIET_START: "00:00:00",
            CONF_QUIET_END: "00:00:00",
            CONF_DIGEST_TIME: "08:00:00",
            CONF_DIGEST_SPEAKERS: ["media_player.kitchen", "assist_satellite.hall"],
        }
    ],
)
async def test_digest_read_aloud(hass: HomeAssistant, entry, freezer) -> None:
    freezer.move_to("2026-12-05 07:00:00+02:00")
    assert await hass.config_entries.async_reload(entry.entry_id)
    hass.states.async_set("tts.speech", "unknown")
    speak = async_mock_service(hass, "tts", "speak")
    announce = async_mock_service(hass, "assist_satellite", "announce")
    await create(hass, name="Bins", due_after=1, due_unit="hour")
    await tick(hass, freezer, timedelta(hours=1, minutes=1))
    message = "Chores today. 1 overdue, 0 due today: Bins"
    assert announce[0].data == {
        "entity_id": ["assist_satellite.hall"],
        "message": message,
    }
    assert speak[0].data == {
        "entity_id": "tts.speech",
        "media_player_entity_id": ["media_player.kitchen"],
        "message": message,
    }


def test_quiet_hours_end_is_next_morning() -> None:
    now = datetime(2026, 12, 1, 23, 30, tzinfo=dt_util.get_default_time_zone())
    end = quiet_hours_end(now, time(22), time(7))
    assert end is not None
    assert end > now


async def test_overdue_reminders_continue_past_full_overflow(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory, phone
) -> None:
    """Reminders and escalation don't depend on the ring still moving.

    An hourly chore with an hour's grace is at 200% the moment it turns
    overdue, so the manager has no progress refresh left to run.
    """
    freezer.move_to(NOON)
    boss = async_mock_service(hass, "notify", "family")
    await create(
        hass,
        name="Bins",
        due_after=1,
        due_unit="hour",
        grace_period={"hours": 1},
        notifications={
            "enabled": True,
            "targets": [PHONE],
            "due": False,
            "overdue_repeat": {"hours": 1},
            "overdue_max": 2,
            "escalate_after": 2,
            "escalation_targets": ["notify.family"],
        },
    )
    await tick(hass, freezer, timedelta(hours=2, seconds=5))
    assert messages(phone) == ["Bins is overdue"]
    await tick(hass, freezer, timedelta(hours=1, seconds=5))
    assert len(phone) == 2
    await tick(hass, freezer, timedelta(seconds=5))
    assert messages(boss) == ["Bins is still not done"]


async def test_concurrent_checks_send_once(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory
) -> None:
    """A second check while a send is in flight doesn't send it again."""
    freezer.move_to(NOON)
    calls: list[ServiceCall] = []

    async def slow(call: ServiceCall) -> None:
        calls.append(call)
        await asyncio.sleep(0)
        await asyncio.sleep(0)

    hass.services.async_register("notify", "mobile_app_anna_phone", slow)
    chore_id = await chore(hass)
    freezer.tick(timedelta(hours=2, seconds=5))
    manager = entry.runtime_data
    manager.async_refresh_all()
    manager.async_refresh_all()
    await hass.async_block_till_done()
    assert messages(calls) == ["Time to: Bins"]
    assert chore_id


async def test_weekly_summary_quiet_in_vacation_mode(
    hass: HomeAssistant, entry: MockConfigEntry, freezer, phone
) -> None:
    freezer.move_to("2026-12-06 17:59:30+02:00")  # a Sunday
    hass.config_entries.async_update_entry(
        entry,
        options={
            **entry.options,
            CONF_WEEKLY_SUMMARY: True,
            CONF_DEFAULT_TARGETS: [PHONE],
        },
    )
    await hass.async_block_till_done()
    await hass.services.async_call(DOMAIN, "pause_all", {}, blocking=True)
    await tick(hass, freezer, timedelta(minutes=1))
    assert phone == []
