# Created by Sanjeev Pandey
# Device registry — maps device types to their implementations.
# To add a new device type: 1) create a new module in devices/, 2) register it here.

import json
from .base import BaseDevice
from .android_tv import AndroidTVDevice

# EXTENSIBILITY: Add new device types here (e.g., "lg_webos": LGWebOSDevice)
DEVICE_TYPES = {
    "android_tv": AndroidTVDevice,
}


class DeviceRegistry:
    """Loads device configs and instantiates the correct device class."""

    def __init__(self, config_path: str = None, config_dict: dict = None):
        self.devices: dict[str, BaseDevice] = {}

        if config_dict:
            raw = config_dict
        elif config_path:
            with open(config_path) as f:
                raw = json.load(f)
        else:
            raw = {"devices": []}

        for dev_conf in raw.get("devices", []):
            dev_type = dev_conf.get("type", "")
            cls = DEVICE_TYPES.get(dev_type)
            if cls:
                device = cls(dev_conf)
                self.devices[device.id] = device

    def get_device(self, device_id: str) -> BaseDevice | None:
        return self.devices.get(device_id)

    def get_all_devices(self) -> list[BaseDevice]:
        return list(self.devices.values())

    def get_device_ids(self) -> list[str]:
        return list(self.devices.keys())
