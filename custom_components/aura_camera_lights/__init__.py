"""Aura Camera Lights: turn lights on when a camera sees a person."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME, Platform
from homeassistant.core import HomeAssistant

from .controller import AuraCameraLightsController

PLATFORMS: list[Platform] = [Platform.SWITCH, Platform.BINARY_SENSOR]

type AuraCameraLightsConfigEntry = ConfigEntry[AuraCameraLightsController]


async def async_setup_entry(hass: HomeAssistant, entry: AuraCameraLightsConfigEntry) -> bool:
    """Set up one camera-lights zone from a config entry."""
    controller = AuraCameraLightsController(
        hass,
        entry.data.get(CONF_NAME, entry.title),
        {**entry.data, **entry.options},
        entry.options,
    )
    entry.runtime_data = controller
    controller.async_start()
    entry.async_on_unload(controller.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: AuraCameraLightsConfigEntry) -> bool:
    """Unload a zone."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(hass: HomeAssistant, entry: AuraCameraLightsConfigEntry) -> None:
    """Reload the zone when its settings change."""
    await hass.config_entries.async_reload(entry.entry_id)
