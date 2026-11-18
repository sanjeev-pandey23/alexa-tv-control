# Created by Sanjeev Pandey
# Base device class — extend this to add new TV types (e.g., LG webOS, Samsung Tizen).

from abc import ABC, abstractmethod


class BaseDevice(ABC):
    """Abstract base for all controllable TV devices."""

    def __init__(self, config: dict):
        self.id = config["id"]
        self.name = config["name"]
        self.manufacturer = config.get("manufacturer", "Unknown")
        self.capabilities = config.get("capabilities", [])
        self.apps = config.get("apps", {})
        self.inputs = config.get("inputs", {})

    @abstractmethod
    def get_control_protocol(self) -> str:
        """Return the control protocol identifier (e.g., 'adb', 'websocket', 'rest')."""
        pass

    @abstractmethod
    def build_command(self, action: str, payload: dict) -> dict:
        """Build a device-specific command dict to send via the bridge."""
        pass

    def get_discovery_response(self, endpoint_id: str) -> dict:
        """Build Alexa Smart Home discovery response for this device."""
        capabilities = []

        capability_map = {
            "power": {
                "type": "AlexaInterface",
                "interface": "Alexa.PowerController",
                "version": "3",
                "properties": {
                    "supported": [{"name": "powerState"}],
                    "proactivelyReported": False,
                    "retrievable": False,
                },
            },
            "volume": {
                "type": "AlexaInterface",
                "interface": "Alexa.Speaker",
                "version": "3",
                "properties": {
                    "supported": [{"name": "volume"}, {"name": "muted"}],
                    "proactivelyReported": False,
                    "retrievable": False,
                },
            },
            "input": {
                "type": "AlexaInterface",
                "interface": "Alexa.InputController",
                "version": "3",
                "properties": {
                    "supported": [{"name": "input"}],
                    "proactivelyReported": False,
                    "retrievable": False,
                },
                "inputs": [{"name": k} for k in self.inputs.keys()],
            },
            "channel": {
                "type": "AlexaInterface",
                "interface": "Alexa.ChannelController",
                "version": "3",
                "properties": {
                    "supported": [{"name": "channel"}],
                    "proactivelyReported": False,
                    "retrievable": False,
                },
            },
            "playback": {
                "type": "AlexaInterface",
                "interface": "Alexa.PlaybackController",
                "version": "3",
                "supportedOperations": [
                    "Play", "Pause", "Stop",
                    "Rewind", "FastForward",
                    "Next", "Previous",
                ],
            },
        }

        # Always include base Alexa interface
        capabilities.append(
            {"type": "AlexaInterface", "interface": "Alexa", "version": "3"}
        )

        for cap in self.capabilities:
            if cap in capability_map:
                capabilities.append(capability_map[cap])

        return {
            "endpointId": endpoint_id,
            "manufacturerName": self.manufacturer,
            "friendlyName": self.name,
            "description": f"{self.manufacturer} TV controlled via Alexa",
            "displayCategories": ["TV"],
            "capabilities": capabilities,
        }
