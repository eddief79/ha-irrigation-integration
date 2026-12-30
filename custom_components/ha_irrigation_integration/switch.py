"""Zone switches for the irrigation integration."""

import json

from homeassistant.components import mqtt
from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up irrigation zone switches."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(IrrigationZoneSwitch(coordinator, zone) for zone in range(1, 7))


class IrrigationZoneSwitch(SwitchEntity):
    """A Zigbee2MQTT irrigation zone switch."""

    def __init__(self, coordinator, zone: int) -> None:
        self.coordinator = coordinator
        self.zone = zone
        self._attr_name = f"Zone {zone}"
        self._attr_unique_id = f"{coordinator.topic}_zone_{zone}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, coordinator.topic)},
        }

    @property
    def is_on(self) -> bool:
        """Return whether the zone is on."""
        value = self.coordinator.data.get(f"state_zone_{self.zone}")
        return str(value).lower() in ("on", "true", "open")

    async def async_turn_on(self, **kwargs) -> None:
        """Turn on the irrigation zone."""
        await mqtt.async_publish(
            self.coordinator.hass,
            f"{self.coordinator.topic}/set",
            json.dumps({f"state_zone_{self.zone}": "ON"}),
        )

    async def async_turn_off(self, **kwargs) -> None:
        """Turn off the irrigation zone."""
        await mqtt.async_publish(
            self.coordinator.hass,
            f"{self.coordinator.topic}/set",
            json.dumps({f"state_zone_{self.zone}": "OFF"}),
        )

    async def async_added_to_hass(self) -> None:
        """Subscribe to coordinator updates."""
        self.coordinator.add_listener(self.async_write_ha_state)

    async def async_will_remove_from_hass(self) -> None:
        """Unsubscribe from coordinator updates."""
        self.coordinator.remove_listener(self.async_write_ha_state)
