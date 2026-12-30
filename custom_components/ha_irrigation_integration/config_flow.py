"""Config flow for ha_irrigation_integration."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import CONF_MQTT_TOPIC, DEFAULT_MQTT_TOPIC, DOMAIN


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow."""

    async def async_step_user(self, user_input=None):
        """Handle the initial step."""
        if user_input is not None:
            topic = user_input[CONF_MQTT_TOPIC].strip("/")
            await self.async_set_unique_id(topic)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"Irrigation controller ({topic})",
                data={CONF_MQTT_TOPIC: topic},
            )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_MQTT_TOPIC, default=DEFAULT_MQTT_TOPIC
                    ): selector.TextSelector(),
                }
            ),
        )
