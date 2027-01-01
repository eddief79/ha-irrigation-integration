"""The ha_irrigation_integration custom integration."""

import json
import uuid
import logging

import voluptuous as vol
from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.typing import ConfigType

from .const import (
    CONF_MQTT_TOPIC,
    DOMAIN,
    EVENT_REQUEST_RESULT,
    EVENT_WATERING_FINISHED,
    SERVICE_START_WATERING,
    SERVICE_STOP_WATERING,
)

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR, Platform.SWITCH]

SERVICE_SCHEMA = vol.Schema(
    {
        vol.Optional("device_id"): vol.Any(str, [str]),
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

    async def handle_start_watering(call) -> None:
        device_ids = call.data.get("device_id")
        if isinstance(device_ids, str):
            device_ids = [device_ids]
        coordinators = _coordinators_for_devices(hass, device_ids)
        if not coordinators:
            raise ValueError("Select an irrigation controller")

        request = {
            "id": call.data.get("request_id") or str(uuid.uuid4()),
            "zone": call.data["zone"],
            "target_type": call.data["target_type"],
            "target_value": call.data["target_value"],
        }
        for coordinator in coordinators:
            await mqtt.async_publish(
                hass,
                f"{coordinator.topic}/set",
                json.dumps({"request_watering": request}),
            )

    async def handle_stop_watering(call) -> None:
        device_ids = call.data.get("device_id")
        if isinstance(device_ids, str):
            device_ids = [device_ids]

        coordinators = _coordinators_for_devices(hass, device_ids)
        if not coordinators:
            raise ValueError("Select an irrigation controller")

        request = {
            "id": call.data.get("request_id") or str(uuid.uuid4()),
            "zone": call.data["zone"],
        }

        for coordinator in coordinators:
            await mqtt.async_publish(
                hass,
                f"{coordinator.topic}/set",
                json.dumps({"request_stop_watering": request}),
            )

    hass.services.async_register(
        DOMAIN,
        SERVICE_START_WATERING,
        handle_start_watering,
        schema=SERVICE_SCHEMA,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_STOP_WATERING,
        handle_stop_watering,
        schema=SERVICE_SCHEMA,
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up an integration entry."""
    topic = entry.data[CONF_MQTT_TOPIC]
    coordinator = IrrigationCoordinator(hass, topic)
    await coordinator.async_start()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    coordinator.device_id = _async_create_device(hass, entry)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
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
        self.device_id: str | None = None
        self._last_request_result_id: str | None = None
        self._last_watering_finished_id: str | None = None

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

        request_result = payload.get("request_result")

        if isinstance(request_result, dict):
            request_id = request_result.get("id")

            if request_id and request_id != self._last_request_result_id:
                self._last_request_result_id = request_id

                _LOGGER.debug(
                    "Irrigation request result received: %s", request_result
                )

                self.hass.add_job(
                    self.hass.bus.async_fire,
                    EVENT_REQUEST_RESULT,
                    {
                        "request_id": request_id,
                        "zone": request_result.get("zone"),
                        "status": request_result.get("status"),
                        "rejection_reason": request_result.get("rejection_reason"),
                    },
                )
        
        if payload.get("action") == "watering_finished":
            request_id = payload.get("request_id")

            if request_id and request_id != self._last_watering_finished_id:
                self._last_watering_finished_id = request_id

                _LOGGER.debug(
                    "Irrigation watering finished received: %s",
                    payload,
                )

                self.hass.add_job(
                    self.hass.bus.async_fire,
                    EVENT_WATERING_FINISHED,
                    {
                        "request_id": request_id,
                        "zone": payload.get("zone"),
                        "status": payload.get("status"),
                        "abort_reason": payload.get("abort_reason"),
                        "duration_min": payload.get("duration_min"),
                        "volume_l": payload.get("volume_l"),
                    },
                )

        for update_callback in list(self.listeners):
            update_callback()


def _async_create_device(hass: HomeAssistant, entry: ConfigEntry) -> str:
    """Create or update the Home Assistant device for this controller."""
    registry = dr.async_get(hass)
    topic = entry.data[CONF_MQTT_TOPIC]
    device = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, topic)},
        name=f"Irrigation controller ({topic})",
        manufacturer="Open Irrigation",
        model="IrrigationESP32-6Z",
    )
    return device.id


def _coordinators_for_devices(
    hass: HomeAssistant, device_ids: list[str] | None
) -> list[IrrigationCoordinator]:
    """Resolve selected devices to configured controller coordinators."""
    entries = hass.data[DOMAIN]
    coordinators = [
        coordinator
        for coordinator in entries.values()
        if isinstance(coordinator, IrrigationCoordinator)
    ]
    if not device_ids:
        if len(coordinators) > 1:
            raise ValueError("Select an irrigation controller")
        return coordinators

    selected = set(device_ids)
    return [
        coordinator
        for coordinator in coordinators
        if coordinator.device_id in selected
    ]
