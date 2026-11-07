# Created by Sanjeev Pandey
# Handles Alexa.Discovery — returns all registered devices and their capabilities.

from devices.registry import DeviceRegistry


def handle_discovery(request: dict, registry: DeviceRegistry) -> dict:
    """Build discovery response listing all devices and their capabilities."""
    endpoints = []
    for device in registry.get_all_devices():
        endpoints.append(device.get_discovery_response(device.id))

    return {
        "event": {
            "header": {
                "namespace": "Alexa.Discovery",
                "name": "Discover.Response",
                "payloadVersion": "3",
                "messageId": request["directive"]["header"].get("messageId", ""),
            },
            "payload": {"endpoints": endpoints},
        }
    }
