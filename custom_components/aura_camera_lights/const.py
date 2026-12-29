"""Constants for Aura Camera Lights."""

from __future__ import annotations

DOMAIN = "aura_camera_lights"

CONF_PERSON_SENSORS = "person_sensors"
CONF_MOTION_SENSORS = "motion_sensors"
CONF_LIGHTS = "lights"
CONF_ACTIVE_WHEN = "active_when"
CONF_START_TIME = "start_time"
CONF_END_TIME = "end_time"
CONF_OFF_DELAY = "off_delay"
CONF_BRIGHTNESS = "brightness"
CONF_PERSON_ONLY = "person_only"

ACTIVE_ALWAYS = "always"
ACTIVE_DARK = "dark"
ACTIVE_TIME_WINDOW = "time_window"
ACTIVE_WHEN_OPTIONS = [ACTIVE_ALWAYS, ACTIVE_DARK, ACTIVE_TIME_WINDOW]

DEFAULT_ACTIVE_WHEN = ACTIVE_DARK
DEFAULT_START_TIME = "18:00:00"
DEFAULT_END_TIME = "06:00:00"
DEFAULT_OFF_DELAY = 120  # seconds
DEFAULT_BRIGHTNESS = 100  # percent
DEFAULT_PERSON_ONLY = False

# Option keys that live in entry.options (everything except name and lists).
OPTION_KEYS = (
    CONF_ACTIVE_WHEN,
    CONF_START_TIME,
    CONF_END_TIME,
    CONF_OFF_DELAY,
    CONF_BRIGHTNESS,
    CONF_PERSON_ONLY,
)
