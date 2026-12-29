"""Binary sensor that is on while a zone is holding its lights on."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AuraCameraLightsConfigEntry
from .entity import AuraCameraLightsEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AuraCameraLightsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([AuraCameraLightsActive(entry, entry.runtime_data, "lights_held_on")])


class AuraCameraLightsActive(AuraCameraLightsEntity, BinarySensorEntity):
    """On while the cameras are keeping this zone's lights on."""

    @property
    def is_on(self) -> bool:
        return self._controller.lights_on_by_zone
