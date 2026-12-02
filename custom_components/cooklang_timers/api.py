"""Minimal async client for the Cooklang timer API."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any
from urllib.parse import quote

from aiohttp import ClientSession, ClientTimeout


class CooklangApiError(Exception):
    """Raised when the Cooklang app answers with an error."""


class CooklangClient:
    """Talk to one Cooklang app."""

    def __init__(self, session: ClientSession, url: str, token: str = "") -> None:
        """Initialize the client."""
        self._session = session
        self._base = url.rstrip("/")
        self._headers = {"authorization": f"Bearer {token}"} if token else {}

    async def get_timers(self) -> dict[str, Any]:
        """Return the current local and external timers."""
        return await self._json("GET", "/api/timers")

    async def create_timer(self, name: str | None, seconds: int) -> dict[str, Any]:
        """Create a local cook timer."""
        return await self._json(
            "POST", "/api/timers", {"name": name, "seconds": seconds}
        )

    async def action(self, timer_id: str, action: str, **extra: Any) -> dict[str, Any]:
        """Pause, resume or add time to a timer."""
        return await self._json(
            "POST", f"/api/timers/{quote(timer_id, safe='')}/{action}", extra or None
        )

    async def remove(self, timer_id: str) -> dict[str, Any]:
        """Remove a timer."""
        return await self._json(
            "POST", f"/api/timers/{quote(timer_id, safe='')}/remove"
        )

    async def push_external(self, timers: list[dict[str, Any]]) -> dict[str, Any]:
        """Replace the read-only list of Home Assistant timers."""
        return await self._json("POST", "/api/timers/external", {"timers": timers})

    async def stream(self) -> AsyncIterator[dict[str, Any]]:
        """Yield timer snapshots from the server-sent event stream."""
        timeout = ClientTimeout(total=None, connect=10, sock_read=45)
        async with self._session.get(
            f"{self._base}/api/timers/stream",
            headers=self._headers,
            timeout=timeout,
        ) as response:
            if response.status == 401:
                raise CooklangApiError("the Cooklang timer token was rejected")
            response.raise_for_status()
            event: str | None = None
            data: list[str] = []
            async for raw in response.content:
                line = raw.decode("utf-8", "replace").rstrip("\r\n")
                if not line:
                    if event == "snapshot" and data:
                        yield json.loads("\n".join(data))
                    event = None
                    data = []
                elif line.startswith("event:"):
                    event = line[6:].strip()
                elif line.startswith("data:"):
                    data.append(line[5:].strip())

    async def _json(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        timeout = ClientTimeout(total=10)
        async with self._session.request(
            method,
            f"{self._base}{path}",
            json=body,
            headers=self._headers,
            timeout=timeout,
        ) as response:
            if response.status == 401:
                raise CooklangApiError("the Cooklang timer token was rejected")
            if response.status >= 400:
                raise CooklangApiError(f"the Cooklang app returned HTTP {response.status}")
            if response.status == 204:
                return {}
            payload = await response.json(content_type=None)
            return payload if isinstance(payload, dict) else {}
