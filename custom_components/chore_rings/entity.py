"""Base entities for Chore Rings: every entity sits on the one Chore Rings device."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import slugify

from .const import (
    CONF_HOUSEHOLD_NAME,
    DEFAULT_HOUSEHOLD_NAME,
    DOMAIN,
    NAME,
    SIGNAL_CHORE_ADDED,
)
from .coordinator import ChoreManager

if TYPE_CHECKING:
    # Only named in annotations; importing it at runtime logs a deprecation
    # warning on newer Home Assistant versions.
    from homeassistant.helpers.typing import UndefinedType


def device_info(entry: ConfigEntry) -> DeviceInfo:
    """Return the shared Chore Rings device (D-002)."""
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=NAME,
        manufacturer=NAME,
        model={**entry.data, **entry.options}.get(
            CONF_HOUSEHOLD_NAME, DEFAULT_HOUSEHOLD_NAME
        ),
        entry_type=DeviceEntryType.SERVICE,
    )


class ChoreRingsEntity(Entity):
    """An entity on the Chore Rings device that follows the chore manager."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, manager: ChoreManager, chore_id: str | None = None) -> None:
        """Create the entity for one chore, or household-wide if chore_id is None."""
        self.manager = manager
        self.chore_id = chore_id
        self._attr_device_info = device_info(manager.entry)

    async def async_added_to_hass(self) -> None:
        """Follow updates from the chore manager."""
        self.async_on_remove(
            self.manager.async_add_listener(self._handle_update, self.chore_id)
        )

    @callback
    def _handle_update(self) -> None:
        if self.chore_id is not None and not self.manager.has_chore(self.chore_id):
            return
        self.async_write_ha_state()


class ChoreEntity(ChoreRingsEntity):
    """An entity for one chore, named "<chore> <thing>"."""

    chore_id: str
    key: str
    platform_domain: str

    def __init__(self, manager: ChoreManager, chore_id: str) -> None:
        """Create the entity and suggest `<platform>.<chore>_<key>` as its id."""
        super().__init__(manager, chore_id)
        chore = manager.chore(chore_id)
        self._attr_unique_id = f"{chore_id}_{self.key}"
        self._attr_translation_key = self.key
        self._attr_translation_placeholders = {"chore": chore.name}
        self.entity_id = f"{self.platform_domain}.{slugify(chore.name)}_{self.key}"

    @property
    def available(self) -> bool:
        """Return False once the chore is gone."""
        return self.manager.has_chore(self.chore_id)

    @property
    def name(self) -> str | UndefinedType | None:
        """Return "<chore> <thing>", following renames of the chore."""
        if self.available:
            chore_name = self.manager.chore(self.chore_id).name
            if self._attr_translation_placeholders.get("chore") != chore_name:
                self._attr_translation_placeholders = {"chore": chore_name}
        if not self.platform_data:
            return self._name_internal(None, {})
        return self._name_internal(
            self._device_class_name, self.platform_data.platform_translations
        )


def setup_chore_platform(
    hass: HomeAssistant,
    entry: ConfigEntry,
    manager: ChoreManager,
    async_add_entities: AddConfigEntryEntitiesCallback,
    factory: Callable[[ChoreManager, str], list[Entity]],
) -> None:
    """Add a platform's entities for every chore, now and when chores are added."""
    entities: list[Entity] = []
    for chore_id in manager.chore_ids:
        entities.extend(factory(manager, chore_id))
    async_add_entities(entities)

    @callback
    def add(chore_id: str) -> None:
        async_add_entities(factory(manager, chore_id))

    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_CHORE_ADDED, add))


def setup_extra_chore_platform(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    domain: str,
    *entity_types: Callable[[ChoreManager, str], Entity],
) -> None:
    """Add these entities for every chore, or none in minimal-entities mode."""
    manager: ChoreManager = entry.runtime_data
    if manager.settings.minimal_entities:
        remove_stale_entities(hass, entry, domain, set())
        return

    def factory(manager: ChoreManager, chore_id: str) -> list[Entity]:
        return [entity_type(manager, chore_id) for entity_type in entity_types]

    setup_chore_platform(hass, entry, manager, async_add_entities, factory)


def remove_stale_entities(
    hass: HomeAssistant, entry: ConfigEntry, domain: str, keep: set[str]
) -> None:
    """Remove a platform's registry entries whose unique id is not in `keep`."""
    registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity.domain == domain and entity.unique_id not in keep:
            registry.async_remove(entity.entity_id)
