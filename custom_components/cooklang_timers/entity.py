"""A timer list entity mirroring the Cooklang app."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, override

from homeassistant.components.timer_list import (
    TimerItem,
    TimerListEntity,
    TimerListEntityFeature,
    TimerListEventType,
    TimerStatus,
    async_get_timer_list_entity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from .api import CooklangClient
from .const import (
    CONF_TOKEN,
    CONF_URL,
    DEFAULT_NAME,
    DOMAIN,
    POLL_INTERVAL,
    PUSH_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


class CooklangTimerList(TimerListEntity):
    """The Cooklang app's timers, mirrored into Home Assistant."""

    _attr_has_entity_name = False
    _attr_should_poll = False
    _attr_supported_features = (
        TimerListEntityFeature.CREATE_TIMER
        | TimerListEntityFeature.PAUSE_TIMER
        | TimerListEntityFeature.CANCEL_TIMER
        | TimerListEntityFeature.FINISH_TIMER
        | TimerListEntityFeature.ADD_TIME
        | TimerListEntityFeature.REMOVE_TIMER
    )

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the mirrored timer list."""
        super().__init__()
        data = {**entry.data, **entry.options}
        self._client = CooklangClient(
            async_get_clientsession(hass),
            data[CONF_URL],
            str(data.get(CONF_TOKEN) or ""),
        )
        self._timers: dict[str, TimerItem] = {}
        self._available = False
        self._announced: set[str] = set()
        self._removing: set[str] = set()
        self._last_push: str | None = None
        self._task: asyncio.Task | None = None
        self._attr_unique_id = f"{entry.entry_id}_timer_list"
        self._attr_name = DEFAULT_NAME

    @property
    @override
    def timers(self) -> list[TimerItem]:
        """Return the timers currently held by the app."""
        return list(self._timers.values())

    @property
    @override
    def available(self) -> bool:
        """Return False while the app is unreachable."""
        return self._available

    async def async_added_to_hass(self) -> None:
        """Start the stream and the Home Assistant timer push."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(
                self.hass,
                self._async_push_external,
                timedelta(seconds=PUSH_INTERVAL),
            )
        )
        self._task = self.hass.async_create_background_task(
            self._async_run(), f"{DOMAIN}_stream"
        )
        self.async_on_remove(self._cancel_task)

    def _cancel_task(self) -> None:
        """Stop the background stream task."""
        if self._task is not None:
            self._task.cancel()

    async def _async_run(self) -> None:
        """Follow the app stream, polling while it is down."""
        backoff = 1
        while True:
            try:
                async for snapshot in self._client.stream():
                    self._apply_snapshot(snapshot)
                    backoff = 1
            except asyncio.CancelledError:
                raise
            except Exception as error:  # noqa: BLE001 - offline is expected
                _LOGGER.debug("Cooklang stream disconnected: %s", error)

            self._set_available(False)
            deadline = self.hass.loop.time() + backoff
            while self.hass.loop.time() < deadline:
                try:
                    self._apply_snapshot(await self._client.get_timers())
                except asyncio.CancelledError:
                    raise
                except Exception as error:  # noqa: BLE001 - offline is expected
                    _LOGGER.debug("Cooklang poll failed: %s", error)
                    self._set_available(False)
                await asyncio.sleep(POLL_INTERVAL)
            backoff = min(backoff * 2, 30)

    def _set_available(self, available: bool) -> None:
        """Write the availability change to Home Assistant."""
        if self._available == available:
            self._available = available
            return
        self._available = available
        self.async_write_ha_state()

    def _apply_snapshot(self, payload: dict[str, Any]) -> None:
        """Replace the local copy with a snapshot from the app."""
        raw_timers = payload.get("timers")
        if not isinstance(raw_timers, list):
            return
        now = dt_util.utcnow()
        seen: set[str] = set()
        finished: list[TimerItem] = []
        for raw in raw_timers:
            item = self._item_from(raw, now)
            if item is None:
                continue
            previous = self._timers.get(item.timer_id)
            seen.add(item.timer_id)
            self._timers[item.timer_id] = item
            if (
                item.status == TimerStatus.FINISHED
                and (previous is None or previous.status != TimerStatus.FINISHED)
                and item.timer_id not in self._announced
            ):
                finished.append(item)

        for timer_id in list(self._timers):
            if timer_id in seen:
                continue
            self._timers.pop(timer_id, None)
            self._announced.discard(timer_id)
            self._removing.discard(timer_id)

        self._available = True
        if finished:
            for item in finished:
                self._announced.add(item.timer_id)
                self._notify(TimerListEventType.FINISHED, item)
            return
        self.async_write_ha_state()

    def _item_from(self, raw: Any, now: datetime) -> TimerItem | None:
        """Build a TimerItem from an app timer without losing local history."""
        if not isinstance(raw, dict) or not raw.get("id"):
            return None
        timer_id = str(raw["id"])
        try:
            status = TimerStatus(str(raw.get("state", "active")))
        except ValueError:
            status = TimerStatus.ACTIVE
        try:
            remaining = timedelta(
                seconds=max(0.0, float(raw.get("remaining") or 0))
            )
        except (TypeError, ValueError):
            remaining = timedelta(0)

        existing = self._timers.get(timer_id)
        created_at = existing.created_at if existing else None
        if created_at is None:
            created_at = self._parse_time(raw.get("updated_at")) or now
        created_duration = (
            existing.created_duration
            if existing
            else max(remaining, timedelta(seconds=1))
        )
        item = TimerItem(
            timer_id=timer_id,
            name=str(raw["name"]) if raw.get("name") else None,
            status=status,
            created_duration=created_duration,
            created_at=created_at,
        )
        item.total_duration = max(
            item.created_duration,
            existing.total_duration if existing else timedelta(0),
            remaining,
        )
        if status == TimerStatus.ACTIVE:
            item.finishes_at = now + remaining
        elif status == TimerStatus.PAUSED:
            item.paused_remaining = remaining
        else:
            item.ended_at = (
                existing.ended_at
                if existing and existing.ended_at is not None
                else now
            )
        return item

    @staticmethod
    def _parse_time(value: Any) -> datetime | None:
        """Parse an ISO timestamp into a UTC datetime."""
        parsed = dt_util.parse_datetime(str(value)) if value else None
        return dt_util.as_utc(parsed) if parsed else None

    def _get_timer(self, timer_id: str) -> TimerItem:
        """Return a timer or raise the standard service error."""
        timer = self._timers.get(timer_id)
        if timer is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="timer_not_found",
                translation_placeholders={"timer_id": timer_id},
            )
        return timer

    def _merge(self, raw: Any) -> TimerItem | None:
        """Apply one timer returned by a REST call."""
        item = self._item_from(raw, dt_util.utcnow())
        if item is not None:
            self._timers[item.timer_id] = item
        return item

    @override
    async def async_create_timer(
        self, *, name: str | None, duration: timedelta
    ) -> str:
        """Create a timer in the app."""
        raw = await self._client.create_timer(
            name, max(1, int(round(duration.total_seconds())))
        )
        item = self._merge(raw)
        if item is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="timer_not_found",
                translation_placeholders={"timer_id": ""},
            )
        self._notify(TimerListEventType.CREATED, item)
        return item.timer_id

    @override
    async def async_pause_timer(self, timer_id: str) -> None:
        """Pause an active timer."""
        timer = self._get_timer(timer_id)
        if timer.status != TimerStatus.ACTIVE:
            return
        item = self._merge(await self._client.action(timer_id, "pause"))
        if item is not None:
            self._notify(TimerListEventType.PAUSED, item)

    @override
    async def async_unpause_timer(self, timer_id: str) -> None:
        """Resume a paused timer."""
        timer = self._get_timer(timer_id)
        if timer.status != TimerStatus.PAUSED:
            return
        item = self._merge(await self._client.action(timer_id, "resume"))
        if item is not None:
            self._notify(TimerListEventType.UNPAUSED, item)

    @override
    async def async_add_time(self, timer_id: str, duration: timedelta) -> None:
        """Add or subtract time on a timer."""
        timer = self._get_timer(timer_id)
        if timer.status not in (TimerStatus.ACTIVE, TimerStatus.PAUSED) or not duration:
            return
        item = self._merge(
            await self._client.action(
                timer_id, "add", seconds=duration.total_seconds()
            )
        )
        if item is None:
            return
        if item.status == TimerStatus.FINISHED:
            if timer_id not in self._announced:
                self._announced.add(timer_id)
                self._notify(TimerListEventType.FINISHED, item)
        else:
            self._notify(TimerListEventType.TIME_CHANGED, item, delta=duration)

    @override
    async def async_finish_timer(self, timer_id: str) -> None:
        """Finish a timer early."""
        timer = self._get_timer(timer_id)
        if timer.status in (TimerStatus.FINISHED, TimerStatus.CANCELLED):
            return
        remaining = timer.remaining_at(dt_util.utcnow()).total_seconds()
        item = self._merge(
            await self._client.action(timer_id, "add", seconds=-(remaining + 1))
        )
        if item is not None and timer_id not in self._announced:
            self._announced.add(timer_id)
            self._notify(TimerListEventType.FINISHED, item)

    @override
    async def async_cancel_timer(self, timer_id: str) -> None:
        """Cancel a timer without announcing it."""
        timer = self._get_timer(timer_id)
        if timer.status in (TimerStatus.FINISHED, TimerStatus.CANCELLED):
            return
        await self._client.remove(timer_id)
        self._timers.pop(timer_id, None)
        self._notify(TimerListEventType.CANCELLED, timer)

    @override
    async def async_remove_timer(self, timer_id: str) -> None:
        """Remove a timer from the app."""
        timer = self._get_timer(timer_id)
        await self._client.remove(timer_id)
        self._timers.pop(timer_id, None)
        self._notify(TimerListEventType.REMOVED, timer)

    async def async_remove_app_timer(self, timer_id: str) -> None:
        """Clear a finished timer from the app after it was announced."""
        if timer_id in self._removing:
            return
        self._removing.add(timer_id)
        try:
            await self._client.remove(timer_id)
        except Exception as error:  # noqa: BLE001 - retried on the next stream
            self._removing.discard(timer_id)
            _LOGGER.warning("Could not clear finished Cooklang timer: %s", error)

    async def _async_push_external(self, now: datetime | None = None) -> None:
        """Send the other Home Assistant timer lists to the app, read-only."""
        timers: list[dict[str, Any]] = []
        for state in self.hass.states.async_all("timer_list"):
            if state.entity_id == self.entity_id:
                continue
            source = async_get_timer_list_entity(self.hass, state.entity_id)
            if source is None:
                continue
            for item in source.timers:
                if item.status not in (TimerStatus.ACTIVE, TimerStatus.PAUSED):
                    continue
                timers.append(
                    {
                        "id": f"{state.entity_id}:{item.timer_id}",
                        "name": item.name or "Timer",
                        "state": item.status.value,
                        "remaining": max(
                            0,
                            int(
                                item.remaining_at(
                                    dt_util.utcnow()
                                ).total_seconds()
                            ),
                        ),
                        "source": state.entity_id,
                        "updated_at": state.last_updated.isoformat(),
                    }
                )
        signature = repr(timers)
        if signature == self._last_push:
            return
        try:
            await self._client.push_external(timers)
            self._last_push = signature
        except Exception as error:  # noqa: BLE001 - the app may be offline
            _LOGGER.debug("Could not push Home Assistant timers to Cooklang: %s", error)
