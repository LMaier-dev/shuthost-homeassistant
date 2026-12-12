from __future__ import annotations

from collections.abc import Callable

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import HostData, ShutHostConfigEntry, ShutHostCoordinator
from .const import DOMAIN


class ShutHostEntity(CoordinatorEntity[ShutHostCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: ShutHostCoordinator, host: str, key: str) -> None:
        super().__init__(coordinator)
        self.host = host
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{host}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{coordinator.config_entry.entry_id}_{host}")},
            name=host,
            manufacturer="ShutHost",
        )

    @property
    def host_data(self) -> HostData | None:
        return self.coordinator.data.get(self.host)

    @property
    def available(self) -> bool:
        return super().available and self.host_data is not None


def add_host_entities(
    entry: ShutHostConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    factory: Callable[[ShutHostCoordinator, str], ShutHostEntity],
) -> None:
    """Add entities for current hosts and for hosts added to the coordinator config later."""
    coordinator = entry.runtime_data
    known: set[str] = set()

    def _sync() -> None:
        new = set(coordinator.data) - known
        known.update(new)
        if new:
            async_add_entities(factory(coordinator, h) for h in sorted(new))

    _sync()
    entry.async_on_unload(coordinator.async_add_listener(_sync))
