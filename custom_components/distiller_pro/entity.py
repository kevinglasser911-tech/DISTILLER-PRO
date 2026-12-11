"""Shared device identity."""
from homeassistant.const import CONF_HOST
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from . import DOMAIN

class DistillerEntity(CoordinatorEntity):
    _attr_has_entity_name = True
    def __init__(self, coordinator, entry, key, name):
        super().__init__(coordinator)
        self.key = key
        self._attr_name = name
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id)},
            name="DISTILLER PRO", manufacturer="DISTILLER PRO", model="ESP32-C3",
            sw_version=coordinator.data["state"].get("firmware"),
            configuration_url=f"http://{entry.data[CONF_HOST]}/ha",
        )
    @property
    def value(self):
        return self.coordinator.data["state"].get(self.key)
