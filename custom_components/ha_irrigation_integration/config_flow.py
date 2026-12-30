"""Config flow for ha_irrigation_integration."""

from homeassistant import config_entries

from .const import DOMAIN


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow."""

    async def async_step_user(self, user_input=None):
        """Handle the initial step."""
        if user_input is not None:
            return self.async_create_entry(
                title="HA Irrigation Integration",
                data={},
            )

        return self.async_show_form(step_id="user")
