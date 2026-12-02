"""Config flow for the Cooklang Timers integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_MEDIA_PLAYER,
    CONF_SOUND_URL,
    CONF_SOUND_WAIT,
    CONF_TTS_ENTITY,
    DEFAULT_NAME,
    DEFAULT_SOUND_WAIT,
    DOMAIN,
)

MEDIA_PLAYER = selector.EntitySelector(selector.EntitySelectorConfig(domain="media_player"))
TTS_ENTITY = selector.EntitySelector(selector.EntitySelectorConfig(domain="tts"))


def _schema(include_name: bool) -> vol.Schema:
    fields: dict[Any, Any] = {}
    if include_name:
        fields[vol.Required("name", default=DEFAULT_NAME)] = str
    fields[vol.Required(CONF_MEDIA_PLAYER)] = MEDIA_PLAYER
    fields[vol.Optional(CONF_TTS_ENTITY)] = TTS_ENTITY
    fields[vol.Optional(CONF_SOUND_URL, default="")] = str
    fields[vol.Optional(CONF_SOUND_WAIT, default=DEFAULT_SOUND_WAIT)] = vol.All(
        vol.Coerce(int), vol.Range(min=0, max=60)
    )
    return vol.Schema(fields)


def _clean(user_input: dict[str, Any]) -> dict[str, Any]:
    data = dict(user_input)
    data[CONF_SOUND_URL] = str(data.get(CONF_SOUND_URL) or "").strip()
    data.setdefault(CONF_SOUND_WAIT, DEFAULT_SOUND_WAIT)
    if not data.get(CONF_TTS_ENTITY):
        data.pop(CONF_TTS_ENTITY, None)
    return data


class CooklangTimersConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a Cooklang timer list."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Create the timer list."""
        if user_input is not None:
            data = _clean(user_input)
            await self.async_set_unique_id(f"{DOMAIN}_{data['name']}")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=data["name"], data=data)
        return self.async_show_form(step_id="user", data_schema=_schema(True))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return CooklangTimersOptionsFlow()


class CooklangTimersOptionsFlow(OptionsFlow):
    """Change the media player, TTS entity and sound."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        """Edit the audio settings."""
        if user_input is not None:
            return self.async_create_entry(title="", data=_clean(user_input))
        return self.async_show_form(step_id="init", data_schema=_schema(False))
