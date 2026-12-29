"""The logic that turns lights on when a camera sees someone."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime, time
import logging
from typing import Any

from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.helpers.sun import is_up
from homeassistant.util import dt as dt_util

from .const import (
    ACTIVE_ALWAYS,
    ACTIVE_DARK,
    ACTIVE_TIME_WINDOW,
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
)

_LOGGER = logging.getLogger(__name__)


def _parse_time(value: str) -> time:
    parsed = dt_util.parse_time(value)
    if parsed is None:
        raise ValueError(f"Invalid time: {value}")
    return parsed


def in_time_window(now: time, start: time, end: time) -> bool:
    """Return True if now is inside start..end, allowing windows past midnight."""
    if start == end:
        return True
    if start < end:
        return start <= now < end
    return now >= start or now < end


class AuraCameraLightsController:
    """Watches detection sensors for one zone and drives its lights."""

    def __init__(
        self, hass: HomeAssistant, name: str, data: Mapping[str, Any], options: Mapping[str, Any]
    ) -> None:
        self.hass = hass
        self.name = name
        self.person_sensors: list[str] = list(data.get(CONF_PERSON_SENSORS, []))
        self.motion_sensors: list[str] = list(data.get(CONF_MOTION_SENSORS, []))
        self.lights: list[str] = list(data.get(CONF_LIGHTS, []))

        self.active_when: str = options.get(CONF_ACTIVE_WHEN, DEFAULT_ACTIVE_WHEN)
        self.start_time = _parse_time(options.get(CONF_START_TIME, DEFAULT_START_TIME))
        self.end_time = _parse_time(options.get(CONF_END_TIME, DEFAULT_END_TIME))
        self.off_delay = float(options.get(CONF_OFF_DELAY, DEFAULT_OFF_DELAY))
        self.brightness = int(options.get(CONF_BRIGHTNESS, DEFAULT_BRIGHTNESS))
        self.person_only: bool = bool(options.get(CONF_PERSON_ONLY, DEFAULT_PERSON_ONLY))

        self.enabled = True
        # Lights this zone switched on (so we never switch off lights a person turned on).
        self._lights_we_turned_on: set[str] = set()
        self._off_timer: CALLBACK_TYPE | None = None
        self._unsub_state: CALLBACK_TYPE | None = None
        self._listeners: list[Callable[[], None]] = []

    # ----- lifecycle -------------------------------------------------------

    @property
    def watched_sensors(self) -> list[str]:
        """Sensors that count as a detection with the current settings."""
        if self.person_only:
            return list(self.person_sensors)
        return list(dict.fromkeys(self.person_sensors + self.motion_sensors))

    @property
    def lights_on_by_zone(self) -> bool:
        """True while this zone is holding lights on."""
        return bool(self._lights_we_turned_on)

    @callback
    def async_start(self) -> None:
        """Start listening to detection sensors."""
        sensors = self.watched_sensors
        if sensors:
            self._unsub_state = async_track_state_change_event(
                self.hass, sensors, self._async_sensor_changed
            )

    @callback
    def async_stop(self) -> None:
        """Stop listening and cancel any pending turn-off."""
        if self._unsub_state:
            self._unsub_state()
            self._unsub_state = None
        self._cancel_off_timer()

    @callback
    def async_add_listener(self, update_callback: Callable[[], None]) -> Callable[[], None]:
        """Let entities know when something changes."""
        self._listeners.append(update_callback)

        @callback
        def _remove() -> None:
            self._listeners.remove(update_callback)

        return _remove

    @callback
    def _notify(self) -> None:
        for update_callback in list(self._listeners):
            update_callback()

    @callback
    def async_set_enabled(self, enabled: bool) -> None:
        """Turn the zone's automation on or off."""
        self.enabled = enabled
        self._notify()

    # ----- conditions ------------------------------------------------------

    def is_active_now(self, now: datetime | None = None) -> bool:
        """Return True if the zone is allowed to switch lights on right now."""
        if self.active_when == ACTIVE_ALWAYS:
            return True
        if self.active_when == ACTIVE_DARK:
            return not is_up(self.hass)
        if self.active_when == ACTIVE_TIME_WINDOW:
            local_now = dt_util.as_local(now or dt_util.now()).time()
            return in_time_window(local_now, self.start_time, self.end_time)
        return True

    def _any_detection(self) -> bool:
        for entity_id in self.watched_sensors:
            state = self.hass.states.get(entity_id)
            if state is not None and state.state == STATE_ON:
                return True
        return False

    # ----- events ----------------------------------------------------------

    @callback
    def _async_sensor_changed(self, event: Event[EventStateChangedData]) -> None:
        new_state = event.data["new_state"]
        old_state = event.data["old_state"]
        new = new_state.state if new_state else None
        old = old_state.state if old_state else None
        if new == old:
            return  # attribute-only change

        if new == STATE_ON:
            self.hass.async_create_task(self._async_detection_started())
        elif not self._any_detection():
            self._schedule_off()

    async def _async_detection_started(self) -> None:
        self._cancel_off_timer()
        if self._lights_we_turned_on:
            # Already holding the lights on: someone is still there.
            return
        if not self.enabled:
            _LOGGER.debug("%s: detection ignored, zone is turned off", self.name)
            return
        if not self.is_active_now():
            _LOGGER.debug("%s: detection ignored, outside active hours", self.name)
            return

        to_turn_on = [
            entity_id
            for entity_id in self.lights
            if (state := self.hass.states.get(entity_id)) is not None and state.state == STATE_OFF
        ]
        if not to_turn_on:
            return

        self._lights_we_turned_on.update(to_turn_on)
        _LOGGER.debug("%s: person detected, turning on %s", self.name, to_turn_on)
        await self._async_call(SERVICE_TURN_ON, to_turn_on)
        self._notify()

        # If the detection already cleared while we were switching, start the timer.
        if not self._any_detection():
            self._schedule_off()

    # ----- turning off -----------------------------------------------------

    @callback
    def _schedule_off(self) -> None:
        if not self._lights_we_turned_on:
            return
        self._cancel_off_timer()
        self._off_timer = async_call_later(self.hass, self.off_delay, self._async_off_timer_fired)

    @callback
    def _cancel_off_timer(self) -> None:
        if self._off_timer:
            self._off_timer()
            self._off_timer = None

    async def _async_off_timer_fired(self, _now: datetime) -> None:
        self._off_timer = None
        if self._any_detection():
            return
        lights = [
            entity_id
            for entity_id in self._lights_we_turned_on
            if (state := self.hass.states.get(entity_id)) is not None and state.state == STATE_ON
        ]
        self._lights_we_turned_on.clear()
        if lights:
            _LOGGER.debug("%s: nobody seen for %ss, turning off %s", self.name, self.off_delay, lights)
            await self._async_call(SERVICE_TURN_OFF, sorted(lights))
        self._notify()

    async def _async_call(self, service: str, entity_ids: list[str]) -> None:
        """Call turn_on/turn_off, grouped by domain (light, switch, ...)."""
        by_domain: dict[str, list[str]] = {}
        for entity_id in entity_ids:
            by_domain.setdefault(entity_id.split(".", 1)[0], []).append(entity_id)

        for domain, ids in by_domain.items():
            data: dict[str, Any] = {ATTR_ENTITY_ID: ids}
            if domain == "light" and service == SERVICE_TURN_ON:
                data["brightness_pct"] = self.brightness
            if not self.hass.services.has_service(domain, service):
                domain = "homeassistant"
                data.pop("brightness_pct", None)
            try:
                await self.hass.services.async_call(domain, service, data, blocking=True)
            except Exception:  # noqa: BLE001 - one bad light must not stop the others
                _LOGGER.exception("%s: could not %s %s", self.name, service, ids)
