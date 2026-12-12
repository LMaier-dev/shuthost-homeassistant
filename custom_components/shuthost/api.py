"""Minimal async client for the ShutHost coordinator's HMAC-signed API."""

from __future__ import annotations

import hashlib
import hmac
import time

import aiohttp

# Kill switch the coordinator uses for M2M access to frontend `/api/*` routes; bump when upstream does.
FRONTEND_ENDPOINT_VERSION = "frontendpointV1"


class ShutHostError(Exception):
    """Coordinator unreachable or returned an unexpected response."""


class ShutHostAuthError(ShutHostError):
    """Client id or secret rejected."""


class ShutHostApi:
    def __init__(
        self,
        session: aiohttp.ClientSession,
        url: str,
        client_id: str,
        shared_secret: str,
    ) -> None:
        self._session = session
        self._url = url.rstrip("/")
        self._client_id = client_id
        self._secret = shared_secret.encode()

    def _headers(self, message: str) -> dict[str, str]:
        ts = str(int(time.time()))
        sig = hmac.new(self._secret, f"{ts}|{message}".encode(), hashlib.sha256).hexdigest()
        return {"X-Client-ID": self._client_id, "X-Request": f"{ts}|{message}|{sig}"}

    async def _request(self, method: str, path: str, message: str) -> aiohttp.ClientResponse:
        try:
            resp = await self._session.request(
                method,
                self._url + path,
                headers=self._headers(message),
                timeout=aiohttp.ClientTimeout(total=15),
            )
            await resp.read()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise ShutHostError(f"Cannot reach coordinator: {err}") from err
        if resp.status in (401, 403):
            raise ShutHostAuthError(f"{resp.status}: {await resp.text()}")
        if resp.status >= 400:
            raise ShutHostError(f"{method} {path} failed: {resp.status} {await resp.text()}")
        return resp

    async def hosts_status(self) -> dict[str, str]:
        """Map of every configured host to online/offline/waking/shutting_down."""
        resp = await self._request("GET", "/api/hosts_status", FRONTEND_ENDPOINT_VERSION)
        return await resp.json(content_type=None)

    async def status(self, host: str) -> dict:
        """`{"host_state": ..., "lease_held": bool}`; lease_held only covers this client's lease."""
        resp = await self._request("GET", f"/api/m2m/status/{host}", "status")
        return await resp.json(content_type=None)

    async def lease(self, host: str, action: str) -> str:
        """Take or release this client's lease; returns before the host finished transitioning."""
        resp = await self._request("POST", f"/api/m2m/lease/{host}/{action}?async=true", action)
        return await resp.text()
