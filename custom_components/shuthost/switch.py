"""One switch per host: on = Home Assistant holds a lease, off = lease released."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ShutHostConfigEntry
from .api import ShutHostError
from .entity import ShutHostEntity, add_host_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ShutHostConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    add_host_entities(entry, async_add_entities, LeaseSwitch)


class LeaseSwitch(ShutHostEntity, SwitchEntity):
    _attr_translation_key = "lease"

    def __init__(self, coordinator, host: str) -> None:
        super().__init__(coordinator, host, "lease")

    @property
    def is_on(self) -> bool | None:
        return self.host_data.lease_held if self.host_data else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._lease("take")

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._lease("release")

    async def _lease(self, action: str) -> None:
        try:
            await self.coordinator.api.lease(self.host, action)
        except ShutHostError as err:
            raise HomeAssistantError(f"Lease {action} for {self.host} failed: {err}") from err
        await self.coordinator.async_refresh()
