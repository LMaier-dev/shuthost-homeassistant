"""ShutHost: lease-based Wake-on-LAN and shutdown via a ShutHost coordinator."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_URL, CONF_VERIFY_SSL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ShutHostApi, ShutHostError
from .const import CONF_CLIENT_ID, CONF_SHARED_SECRET

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR, Platform.SWITCH]


@dataclass
class HostData:
    state: str
    lease_held: bool


type ShutHostConfigEntry = ConfigEntry[ShutHostCoordinator]


class ShutHostCoordinator(DataUpdateCoordinator[dict[str, HostData]]):
    def __init__(self, hass: HomeAssistant, entry: ShutHostConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name="ShutHost",
            update_interval=timedelta(seconds=5),
        )
        self.api = ShutHostApi(
            async_get_clientsession(hass, entry.data.get(CONF_VERIFY_SSL, True)),
            entry.data[CONF_URL],
            entry.data[CONF_CLIENT_ID],
            entry.data[CONF_SHARED_SECRET],
        )

    async def _async_update_data(self) -> dict[str, HostData]:
        try:
            states = await self.api.hosts_status()
            details = await asyncio.gather(*(self.api.status(h) for h in states))
        except ShutHostError as err:
            raise UpdateFailed(str(err)) from err
        return {
            host: HostData(d["host_state"], d["lease_held"]) for host, d in zip(states, details, strict=True)
        }


async def async_setup_entry(hass: HomeAssistant, entry: ShutHostConfigEntry) -> bool:
    coordinator = ShutHostCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ShutHostConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
