"""Switch to turn a zone's camera-lights automation on or off."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_OFF
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import AuraCameraLightsConfigEntry
from .entity import AuraCameraLightsEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AuraCameraLightsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([AuraCameraLightsSwitch(entry, entry.runtime_data, "enabled")])


class AuraCameraLightsSwitch(AuraCameraLightsEntity, SwitchEntity, RestoreEntity):
    """On: cameras switch the lights. Off: the zone ignores detections."""

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state == STATE_OFF:
            self._controller.async_set_enabled(False)

    @property
    def is_on(self) -> bool:
        return self._controller.enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._controller.async_set_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._controller.async_set_enabled(False)
