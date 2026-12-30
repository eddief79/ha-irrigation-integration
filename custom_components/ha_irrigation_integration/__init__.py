"""The ha_irrigation_integration custom integration."""

from homeassistant.core import HomeAssistant

from .const import DOMAIN


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the integration."""
    hass.data.setdefault(DOMAIN, {})
    return True


async def async_setup_entry(hass: HomeAssistant, entry) -> bool:
    """Set up an integration entry."""
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {}
    return True
