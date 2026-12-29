"""Constants for the SHHF fan light integration."""

from datetime import timedelta

DOMAIN = "shhf_light"
MANUFACTURER = "SHHF"
DEFAULT_NAME = "风扇灯"

# DataUpdateCoordinator.update_interval needs a timedelta, never a bare int.
SCAN_INTERVAL_SECONDS = 20
DEFAULT_SCAN_INTERVAL = timedelta(seconds=SCAN_INTERVAL_SECONDS)
DEFAULT_TIMEOUT = 8

CONF_IP = "ip"
CONF_TOKEN = "token"
CONF_NAME = "name"
CONF_DID = "did"
CONF_MODEL = "model"

MODEL_SFLA10 = "shhf.light.sfla10"
SUPPORTED_MODEL_PREFIXES = ("shhf.light.",)

# Service (siid) ids as published for shhf.light.sfla10 and confirmed on the device.
SERVICE_LIGHT = 2
SERVICE_LAMP_DELAY = 4
SERVICE_FAN_DELAY = 5
SERVICE_FAN = 8

# Light service: this model only exposes an on/off switch, no dimming, no colour
# temperature. Read live on 2026-12-29: siid 2 answers only for piid 1.
PROP_LIGHT_ON = (SERVICE_LIGHT, 1)

# Lamp delay service (siid 4).
PROP_LAMP_DELAY = (SERVICE_LAMP_DELAY, 1)
PROP_LAMP_DELAY_TIME = (SERVICE_LAMP_DELAY, 2)
PROP_LAMP_DELAY_REMAIN = (SERVICE_LAMP_DELAY, 3)

# Fan delay service (siid 5).
PROP_FAN_DELAY = (SERVICE_FAN_DELAY, 1)
PROP_FAN_DELAY_TIME = (SERVICE_FAN_DELAY, 2)
PROP_FAN_DELAY_REMAIN = (SERVICE_FAN_DELAY, 3)

# Fan service (siid 8).
PROP_FAN_ON = (SERVICE_FAN, 1)
PROP_FAN_LEVEL = (SERVICE_FAN, 2)
PROP_OFF_TO_CENTER = (SERVICE_FAN, 3)
PROP_FAN_MODE = (SERVICE_FAN, 8)
PROP_FAN_DIRECTION = (SERVICE_FAN, 9)

READ_PROPS = (
    PROP_LIGHT_ON,
    PROP_LAMP_DELAY,
    PROP_LAMP_DELAY_TIME,
    PROP_LAMP_DELAY_REMAIN,
    PROP_FAN_DELAY,
    PROP_FAN_DELAY_TIME,
    PROP_FAN_DELAY_REMAIN,
    PROP_FAN_ON,
    PROP_FAN_LEVEL,
    PROP_OFF_TO_CENTER,
    PROP_FAN_MODE,
    PROP_FAN_DIRECTION,
)

# Fan levels: 1-6 on the device, 0 means "no level" (reported while the fan is off).
FAN_LEVEL_MIN = 1
FAN_LEVEL_MAX = 6
FAN_SPEED_COUNT = 6

# Fan mode: 0 = normal wind, 1 = natural wind (the "auto" label of fan-level 0 is
# the same off state, so it is not used as a level).
FAN_MODE_NORMAL = 0
FAN_MODE_NATURAL = 1
PRESET_NORMAL = "normal"
PRESET_NATURAL = "natural"
PRESET_MODES = [PRESET_NORMAL, PRESET_NATURAL]
PRESET_TO_MODE = {PRESET_NORMAL: FAN_MODE_NORMAL, PRESET_NATURAL: FAN_MODE_NATURAL}
MODE_TO_PRESET = {value: key for key, value in PRESET_TO_MODE.items()}

# Delay timer range, in minutes.
DELAY_TIME_MIN = 0
DELAY_TIME_MAX = 720
DELAY_TIME_STEP = 1