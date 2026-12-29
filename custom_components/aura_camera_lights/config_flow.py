"""UI setup for Aura Camera Lights (no YAML needed)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol  # On Home Assistant 2026.9+ this resolves to Probatio.

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    ACTIVE_TIME_WINDOW,
    ACTIVE_WHEN_OPTIONS,
    CONF_ACTIVE_WHEN,
    CONF_BRIGHTNESS,
    CONF_END_TIME,
    CONF_LIGHTS,
    CONF_MOTION_SENSORS,
    CONF_OFF_DELAY,
    CONF_PERSON_ONLY,
    CONF_PERSON_SENSORS,
    CONF_START_TIME,
    DEFAULT_ACTIVE_WHEN,
    DEFAULT_BRIGHTNESS,
    DEFAULT_END_TIME,
    DEFAULT_OFF_DELAY,
    DEFAULT_PERSON_ONLY,
    DEFAULT_START_TIME,
    DOMAIN,
)

SENSOR_SELECTOR = selector.EntitySelector(
    selector.EntitySelectorConfig(domain="binary_sensor", multiple=True)
)
LIGHT_SELECTOR = selector.EntitySelector(
    selector.EntitySelectorConfig(domain=["light", "switch"], multiple=True)
)


def _settings_schema() -> vol.Schema:
    """Fields shared by first setup and the Configure (options) screen."""
    return vol.Schema(
        {
            vol.Required(CONF_PERSON_SENSORS): SENSOR_SELECTOR,
            vol.Optional(CONF_MOTION_SENSORS, default=[]): SENSOR_SELECTOR,
            vol.Required(CONF_LIGHTS): LIGHT_SELECTOR,
            vol.Required(CONF_ACTIVE_WHEN, default=DEFAULT_ACTIVE_WHEN): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=ACTIVE_WHEN_OPTIONS,
                    mode=selector.SelectSelectorMode.LIST,
                    translation_key=CONF_ACTIVE_WHEN,
                )
            ),
            vol.Required(CONF_START_TIME, default=DEFAULT_START_TIME): selector.TimeSelector(),
            vol.Required(CONF_END_TIME, default=DEFAULT_END_TIME): selector.TimeSelector(),
            vol.Required(CONF_OFF_DELAY, default=DEFAULT_OFF_DELAY): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=5,
                    max=3600,
                    step=5,
                    unit_of_measurement="s",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(CONF_BRIGHTNESS, default=DEFAULT_BRIGHTNESS): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1, max=100, step=1, unit_of_measurement="%",
                    mode=selector.NumberSelectorMode.SLIDER,
                )
            ),
            vol.Required(CONF_PERSON_ONLY, default=DEFAULT_PERSON_ONLY): selector.BooleanSelector(),
        }
    )


def _validate(user_input: dict[str, Any]) -> dict[str, str]:
    errors: dict[str, str] = {}
    if not user_input.get(CONF_PERSON_SENSORS):
        errors[CONF_PERSON_SENSORS] = "no_sensors"
    if not user_input.get(CONF_LIGHTS):
        errors[CONF_LIGHTS] = "no_lights"
    if (
        user_input.get(CONF_ACTIVE_WHEN) == ACTIVE_TIME_WINDOW
        and user_input.get(CONF_START_TIME) == user_input.get(CONF_END_TIME)
    ):
        errors[CONF_END_TIME] = "same_times"
    return errors


def _clean(user_input: dict[str, Any]) -> dict[str, Any]:
    data = dict(user_input)
    data[CONF_OFF_DELAY] = int(data[CONF_OFF_DELAY])
    data[CONF_BRIGHTNESS] = int(data[CONF_BRIGHTNESS])
    data.setdefault(CONF_MOTION_SENSORS, [])
    return data


class AuraCameraLightsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a zone: name it, pick cameras and lights."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        schema = vol.Schema({vol.Required(CONF_NAME): selector.TextSelector()}).extend(
            _settings_schema().schema
        )
        if user_input is not None:
            errors = _validate(user_input)
            if not errors:
                name = user_input[CONF_NAME].strip()
                self._async_abort_entries_match({CONF_NAME: name})
                options = _clean({k: v for k, v in user_input.items() if k != CONF_NAME})
                return self.async_create_entry(title=name, data={CONF_NAME: name}, options=options)

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, user_input or {}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> AuraCameraLightsOptionsFlow:
        return AuraCameraLightsOptionsFlow()


class AuraCameraLightsOptionsFlow(OptionsFlow):
    """Change a zone's cameras, lights and timings later."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate(user_input)
            if not errors:
                return self.async_create_entry(data=_clean(user_input))

        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                _settings_schema(), user_input or dict(self.config_entry.options)
            ),
            errors=errors,
        )
