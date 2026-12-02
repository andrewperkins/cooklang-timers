"""Timer list platform for the Cooklang Timers integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .announce import Announcer
from .entity import CooklangTimerList


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the Cooklang timer list entity."""
    entity = CooklangTimerList(hass, entry)
    async_add_entities([entity])

    announcer = Announcer(hass, entry, entity.async_remove_app_timer)
    entry.async_on_unload(entity.async_subscribe_updates(announcer.handle))
