"""The ha_irrigation_integration custom integration."""

import json
import uuid

import voluptuous as vol
from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.typing import ConfigType

from .const import CONF_MQTT_TOPIC, DOMAIN, SERVICE_START_WATERING

PLATFORMS = [Platform.SENSOR, Platform.SWITCH]

SERVICE_SCHEMA = vol.Schema(
    {
        vol.Required("zone"): vol.All(vol.Coerce(int), vol.Range(min=1, max=6)),
        vol.Optional("target_type", default="none"): vol.In(["none", "volume", "time"]),
        vol.Optional("target_value", default=0): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=65535)
        ),
        vol.Optional("request_id"): str,
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the integration."""
    hass.data.setdefault(DOMAIN, {})
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up an integration entry."""
    topic = entry.data[CONF_MQTT_TOPIC]
    coordinator = IrrigationCoordinator(hass, topic)
    await coordinator.async_start()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def handle_start_watering(call) -> None:
        request = {
            "id": call.data.get("request_id") or str(uuid.uuid4()),
            "zone": call.data["zone"],
            "target_type": call.data["target_type"],
            "target_value": call.data["target_value"],
        }
        await mqtt.async_publish(
            hass,
            f"{topic}/set",
            json.dumps({"request_watering": request}),
        )

    hass.services.async_register(
        DOMAIN,
        SERVICE_START_WATERING,
        handle_start_watering,
        schema=SERVICE_SCHEMA,
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload an integration entry."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator.async_stop()
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok


class IrrigationCoordinator:
    """Subscribe to and store Zigbee2MQTT irrigation state."""

    def __init__(self, hass: HomeAssistant, topic: str) -> None:
        self.hass = hass
        self.topic = topic
        self.data: dict = {}
        self.listeners: list = []
        self._unsubscribe = None

    async def async_start(self) -> None:
        """Subscribe to the device state topic."""
        self._unsubscribe = await mqtt.async_subscribe(
            self.hass,
            self.topic,
            self._mqtt_message,
        )

    def async_stop(self) -> None:
        """Unsubscribe from the device state topic."""
        if self._unsubscribe:
            self._unsubscribe()

    def add_listener(self, update_callback) -> None:
        """Register an entity state update callback."""
        self.listeners.append(update_callback)

    def remove_listener(self, update_callback) -> None:
        """Remove an entity state update callback."""
        self.listeners.remove(update_callback)

    def _mqtt_message(self, msg) -> None:
        try:
            payload = json.loads(msg.payload)
        except (TypeError, ValueError):
            return
        self.data = payload
        for update_callback in list(self.listeners):
            update_callback()
