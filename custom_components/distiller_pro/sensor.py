"""Read-only measurements."""
from homeassistant.components.sensor import SensorEntity
from . import DOMAIN
from .entity import DistillerEntity
PARALLEL_UPDATES = 0

DESCRIPTIONS = [
    ("t1", "Канал 1", "°C", "temperature", "measurement"),
    ("t2", "Канал 2", "°C", "temperature", "measurement"),
    ("t3", "Канал 3", "°C", "temperature", "measurement"),
    ("battery", "Заряд", "%", "battery", "measurement"),
    ("rssi", "Wi-Fi", "dBm", "signal_strength", "measurement"),
    ("heap", "Свободная память", "B", "data_size", "measurement"),
    ("pause", "Максимальная пауза цикла", "ms", "duration", None),
    ("uptime", "Время работы", "s", "duration", None),
    ("rate1", "Тренд 1", "°C/min", None, "measurement"),
    ("rate2", "Тренд 2", "°C/min", None, "measurement"),
    ("rate3", "Тренд 3", "°C/min", None, "measurement"),
    ("sensor1", "Состояние датчика 1", None, None, None),
    ("sensor2", "Состояние датчика 2", None, None, None),
    ("sensor3", "Состояние датчика 3", None, None, None),
    ("ready", "Готовность датчиков", None, None, None),
    ("mode", "Код режима", None, None, None),
    ("voltage", "Напряжение аккумулятора", "V", "voltage", "measurement"),
    ("process_seconds", "Длительность процесса", "s", "duration", None),
    ("mode_text", "Текущий режим", None, None, None),
    ("battery_trend", "Тренд напряжения", None, None, None),
    ("power_state", "Состояние питания", None, None, None),
    ("wifi_reconnects", "Переподключения Wi-Fi", None, None, "total_increasing"),
    ("reset_reason", "Причина перезагрузки (код)", None, None, None),
    ("firmware", "Версия прошивки", None, None, None),
    ("telegram_mode", "Режим Telegram", None, None, None),
]

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([DistillerSensor(coordinator, entry, *item) for item in DESCRIPTIONS])

class DistillerSensor(DistillerEntity, SensorEntity):
    def __init__(self, coordinator, entry, key, name, unit, device_class, state_class):
        if key in ("t1", "t2", "t3"):
            names = coordinator.data.get("names", [])
            index = int(key[1]) - 1
            if len(names) > index and isinstance(names[index], str) and names[index]:
                name = names[index]
        super().__init__(coordinator, entry, key, name)
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        self._attr_state_class = state_class

    @property
    def native_value(self):
        return self.value
