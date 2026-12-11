"""Alarm and fault states."""
from homeassistant.components.binary_sensor import BinarySensorEntity
from . import DOMAIN
from .entity import DistillerEntity
PARALLEL_UPDATES = 0

DESCRIPTIONS = [
    ("alarm", "Аварийный порог", "problem"),
    ("warning", "Предупреждение температуры", "problem"),
    ("fault", "Ошибка датчиков", "problem"),
    ("battery_low", "Низкий заряд аккумулятора", "battery"),
    ("battery_critical", "Критический заряд", "problem"),
]

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([DistillerBinary(coordinator, entry, *item) for item in DESCRIPTIONS])

class DistillerBinary(DistillerEntity, BinarySensorEntity):
    def __init__(self, coordinator, entry, key, name, device_class):
        super().__init__(coordinator, entry, key, name)
        self._attr_device_class = device_class

    @property
    def is_on(self):
        return None if self.value is None else self.value == 1
