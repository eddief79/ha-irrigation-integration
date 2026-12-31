"""Sensors for the irrigation integration."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN

SENSORS = (
    ("flow_rate", "Flow rate", "L/min"),
    ("total_volume_l", "Total volume", "L"),
    ("irrigation_error", "Irrigation error", None),
    ("irrigation_state", "Irrigation state", None),
    ("active_zone", "Active zone", None),
    ("zone_volume_l_zone_1", "Zone 1 volume", "L"),
    ("zone_volume_l_zone_2", "Zone 2 volume", "L"),
    ("zone_volume_l_zone_3", "Zone 3 volume", "L"),
    ("zone_volume_l_zone_4", "Zone 4 volume", "L"),
    ("zone_volume_l_zone_5", "Zone 5 volume", "L"),
    ("zone_volume_l_zone_6", "Zone 6 volume", "L"),
    ("last_cycle_volume_l", "Last cycle volume", "L"),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up irrigation sensors."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        IrrigationSensor(coordinator, key, name, unit)
        for key, name, unit in SENSORS
    )


class IrrigationSensor(SensorEntity):
    """A sensor sourced from Zigbee2MQTT."""

    def __init__(self, coordinator, key: str, name: str, unit: str | None) -> None:
        self.coordinator = coordinator
        self._key = key
        self._attr_name = name
        self._attr_native_unit_of_measurement = unit
        self._attr_unique_id = f"{coordinator.topic}_{key}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, coordinator.topic)},
        }

    @property
    def native_value(self):
        """Return the current sensor value."""
        return self.coordinator.data.get(self._key)

    async def async_added_to_hass(self) -> None:
        """Subscribe to coordinator updates."""
        self.coordinator.add_listener(self.async_write_ha_state)

    async def async_will_remove_from_hass(self) -> None:
        """Unsubscribe from coordinator updates."""
        self.coordinator.remove_listener(self.async_write_ha_state)
