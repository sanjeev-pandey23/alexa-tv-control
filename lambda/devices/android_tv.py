# Created by Sanjeev Pandey
# Android TV device implementation — controls TVs via ADB commands sent through the bridge.

from .base import BaseDevice

# ADB keycodes for common actions
KEYCODES = {
    "power": "KEYCODE_POWER",
    "volume_up": "KEYCODE_VOLUME_UP",
    "volume_down": "KEYCODE_VOLUME_DOWN",
    "mute": "KEYCODE_MUTE",
    "channel_up": "KEYCODE_CHANNEL_UP",
    "channel_down": "KEYCODE_CHANNEL_DOWN",
    "input_switch": "KEYCODE_TV_INPUT",
    "home": "KEYCODE_HOME",
    "back": "KEYCODE_BACK",
    "enter": "KEYCODE_ENTER",
    # Media controls
    "play": "KEYCODE_MEDIA_PLAY",
    "pause": "KEYCODE_MEDIA_PAUSE",
    "play_pause": "KEYCODE_MEDIA_PLAY_PAUSE",
    "stop": "KEYCODE_MEDIA_STOP",
    "next": "KEYCODE_MEDIA_NEXT",
    "previous": "KEYCODE_MEDIA_PREVIOUS",
    "rewind": "KEYCODE_MEDIA_REWIND",
    "fast_forward": "KEYCODE_MEDIA_FAST_FORWARD",
}


class AndroidTVDevice(BaseDevice):
    """Android TV controlled via ADB over network."""

    def __init__(self, config: dict):
        super().__init__(config)
        self.ip = config["ip"]
        self.adb_port = config.get("adb_port", 5555)

    def get_control_protocol(self) -> str:
        return "adb"

    def build_command(self, action: str, payload: dict) -> dict:
        """
        Build an ADB command dict for the bridge to execute.
        Returns: {device_ip, protocol, adb_command, adb_args}
        """
        base = {
            "device_ip": f"{self.ip}:{self.adb_port}",
            "protocol": self.get_control_protocol(),
        }

        if action == "power_on" or action == "power_off":
            # ADB power toggle — same keycode for on/off
            base["adb_command"] = "keyevent"
            base["adb_args"] = KEYCODES["power"]

        elif action == "volume_up":
            base["adb_command"] = "keyevent"
            base["adb_args"] = KEYCODES["volume_up"]

        elif action == "volume_down":
            base["adb_command"] = "keyevent"
            base["adb_args"] = KEYCODES["volume_down"]

        elif action == "set_volume":
            # Android TV doesn't have absolute volume via keyevent;
            # bridge will send repeated volume_up/down to approximate
            base["adb_command"] = "set_volume"
            base["adb_args"] = str(payload.get("volume", 50))

        elif action == "mute":
            base["adb_command"] = "keyevent"
            base["adb_args"] = KEYCODES["mute"]

        elif action == "select_input":
            input_name = payload.get("input", "").lower()
            if input_name.startswith("hdmi"):
                # Use intent to switch HDMI input directly
                hdmi_port = self.inputs.get(input_name, 1)
                base["adb_command"] = "intent"
                base["adb_args"] = (
                    f"am broadcast -a android.intent.action.HDMI_PLUGGED "
                    f"--ei android.intent.extra.EXTRA_HDMI_PORT {hdmi_port}"
                )
            else:
                base["adb_command"] = "keyevent"
                base["adb_args"] = KEYCODES["input_switch"]

        elif action == "channel_up":
            base["adb_command"] = "keyevent"
            base["adb_args"] = KEYCODES["channel_up"]

        elif action == "channel_down":
            base["adb_command"] = "keyevent"
            base["adb_args"] = KEYCODES["channel_down"]

        elif action in ("play", "pause", "stop", "next", "previous",
                        "rewind", "fast_forward", "play_pause"):
            base["adb_command"] = "keyevent"
            base["adb_args"] = KEYCODES.get(action, KEYCODES["play_pause"])

        elif action == "launch_app":
            app_name = payload.get("app", "").lower()
            app_component = self.apps.get(app_name)
            if app_component:
                base["adb_command"] = "launch"
                base["adb_args"] = app_component
            else:
                base["adb_command"] = "error"
                base["adb_args"] = f"Unknown app: {app_name}"

        else:
            base["adb_command"] = "error"
            base["adb_args"] = f"Unsupported action: {action}"

        return base
