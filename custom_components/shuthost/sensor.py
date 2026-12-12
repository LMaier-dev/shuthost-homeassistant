"""Power state as reported by the coordinator (independent of who holds leases)."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ShutHostConfigEntry
from .entity import ShutHostEntity, add_host_entities

STATES = ["online", "offline", "waking", "shutting_down"]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ShutHostConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    add_host_entities(entry, async_add_entities, HostStateSensor)


class HostStateSensor(ShutHostEntity, SensorEntity):
    _attr_translation_key = "host_state"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STATES

    def __init__(self, coordinator, host: str) -> None:
        super().__init__(coordinator, host, "state")

    @property
    def native_value(self) -> str | None:
        return self.host_data.state if self.host_data else None
