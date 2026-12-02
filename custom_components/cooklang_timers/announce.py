"""Play a sound and speak the timer name when a Cooklang timer finishes."""

from __future__ import annotations

import asyncio
import logging

from homeassistant.components.timer_list import TimerListEvent, TimerListEventType
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback

from .const import (
    CONF_MEDIA_PLAYER,
    CONF_SOUND_URL,
    CONF_SOUND_WAIT,
    CONF_TTS_ENTITY,
    DEFAULT_SOUND_WAIT,
)

_LOGGER = logging.getLogger(__name__)


class Announcer:
    """React to timer list events for one config entry."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the announcer."""
        self.hass = hass
        self.entry = entry

    @callback
    def handle(self, event: TimerListEvent) -> None:
        """Start the announcement task for a finished timer."""
        if event.event_type != TimerListEventType.FINISHED:
            return
        self.hass.async_create_task(self._announce(event))

    async def _announce(self, event: TimerListEvent) -> None:
        """Play the sound, then speak the timer's name."""
        data = {**self.entry.data, **self.entry.options}
        player = data.get(CONF_MEDIA_PLAYER)
        if not player or self.hass.states.get(player) is None:
            return

        name = event.item.name or "Timer"

        sound = data.get(CONF_SOUND_URL)
        if sound:
            try:
                await self.hass.services.async_call(
                    "media_player",
                    "play_media",
                    {
                        "entity_id": player,
                        "media_content_id": sound,
                        "media_content_type": "music",
                    },
                    blocking=True,
                )
                wait = data.get(CONF_SOUND_WAIT, DEFAULT_SOUND_WAIT)
                if wait:
                    await asyncio.sleep(float(wait))
            except Exception as error:  # noqa: BLE001 - never break the timer
                _LOGGER.warning("Timer sound failed: %s", error)

        tts = data.get(CONF_TTS_ENTITY)
        if tts and self.hass.states.get(tts) is not None:
            try:
                await self.hass.services.async_call(
                    "tts",
                    "speak",
                    {
                        "entity_id": tts,
                        "media_player_entity_id": player,
                        "message": f"Timer {name} is finished",
                    },
                    blocking=True,
                )
            except Exception as error:  # noqa: BLE001 - never break the timer
                _LOGGER.warning("Timer announcement failed: %s", error)
