"""A timer list entity owned by the Cooklang Timers integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.components.timer_list import InMemoryTimerListEntity


class CooklangTimerList(InMemoryTimerListEntity):
    """An in-memory timer list with a stable identity per config entry."""

    _attr_has_entity_name = False

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the timer list."""
        super().__init__()
        self._attr_unique_id = f"{entry.entry_id}_timer_list"
        self._attr_name = entry.data.get("name") or "Cooklang"
