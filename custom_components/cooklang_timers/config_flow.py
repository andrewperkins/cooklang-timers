"""Config flow for the Cooklang Timers integration."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_MEDIA_PLAYER,
    CONF_SOUND_URL,
    CONF_SOUND_WAIT,
    CONF_TOKEN,
    CONF_TTS_ENTITY,
    CONF_URL,
    DEFAULT_NAME,
    DEFAULT_SOUND_WAIT,
    DOMAIN,
)

MEDIA_PLAYER = selector.EntitySelector(selector.EntitySelectorConfig(domain="media_player"))
TTS_ENTITY = selector.EntitySelector(selector.EntitySelectorConfig(domain="tts"))


def _schema(current: dict[str, Any] | None = None) -> vol.Schema:
    """Build the form, prefilled from the current settings."""
    current = current or {}
    fields: dict[Any, Any] = {
        vol.Required(CONF_URL, default=current.get(CONF_URL, "")): str,
        vol.Optional(CONF_TOKEN, default=current.get(CONF_TOKEN, "")): str,
    }
    player = current.get(CONF_MEDIA_PLAYER)
    if player:
        fields[vol.Required(CONF_MEDIA_PLAYER, default=player)] = MEDIA_PLAYER
    else:
        fields[vol.Required(CONF_MEDIA_PLAYER)] = MEDIA_PLAYER
    tts = current.get(CONF_TTS_ENTITY)
    if tts:
        fields[vol.Optional(CONF_TTS_ENTITY, default=tts)] = TTS_ENTITY
    else:
        fields[vol.Optional(CONF_TTS_ENTITY)] = TTS_ENTITY
    fields[vol.Optional(CONF_SOUND_URL, default=current.get(CONF_SOUND_URL, ""))] = str
    fields[
        vol.Optional(CONF_SOUND_WAIT, default=current.get(CONF_SOUND_WAIT, DEFAULT_SOUND_WAIT))
    ] = vol.All(vol.Coerce(int), vol.Range(min=0, max=60))
    return vol.Schema(fields)


def _clean(user_input: dict[str, Any]) -> dict[str, Any]:
    """Normalize form values, rejecting a URL Home Assistant cannot call."""
    url = str(user_input.get(CONF_URL) or "").strip().rstrip("/")
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("invalid_url")
    return {
        CONF_URL: url,
        CONF_TOKEN: str(user_input.get(CONF_TOKEN) or "").strip(),
        CONF_MEDIA_PLAYER: str(user_input[CONF_MEDIA_PLAYER]),
        CONF_TTS_ENTITY: str(user_input.get(CONF_TTS_ENTITY) or "").strip(),
        CONF_SOUND_URL: str(user_input.get(CONF_SOUND_URL) or "").strip(),
        CONF_SOUND_WAIT: int(user_input.get(CONF_SOUND_WAIT, DEFAULT_SOUND_WAIT)),
    }


class CooklangTimersConfigFlow(ConfigFlow, domain=DOMAIN):
    """Connect Home Assistant to a Cooklang app."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the Cooklang URL and audio settings."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                data = _clean(user_input)
            except (KeyError, ValueError):
                errors["base"] = "invalid_url"
            else:
                await self.async_set_unique_id(data[CONF_URL])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=DEFAULT_NAME, data=data)
        return self.async_show_form(
            step_id="user", data_schema=_schema(user_input), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlowWithReload:
        """Return the options flow."""
        return CooklangTimersOptionsFlow()


class CooklangTimersOptionsFlow(OptionsFlowWithReload):
    """Change the Cooklang URL, token or audio settings."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Edit the settings."""
        current = {**self.config_entry.data, **self.config_entry.options}
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                data = _clean(user_input)
            except (KeyError, ValueError):
                errors["base"] = "invalid_url"
            else:
                return self.async_create_entry(title="", data=data)
        return self.async_show_form(
            step_id="init", data_schema=_schema(current), errors=errors
        )
