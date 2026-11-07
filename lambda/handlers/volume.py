# Created by Sanjeev Pandey
# Handles Alexa.Speaker — SetVolume, AdjustVolume, SetMute.

from handlers.response import build_response, publish_command
from devices.registry import DeviceRegistry


def handle_volume(request: dict, registry: DeviceRegistry) -> dict:
    """Handle volume control directives."""
    directive = request["directive"]
    header = directive["header"]
    endpoint_id = directive["endpoint"]["endpointId"]
    payload = directive.get("payload", {})
    action_name = header["name"]

    device = registry.get_device(endpoint_id)
    if not device:
        return build_response(header, endpoint_id, error="NO_SUCH_ENDPOINT")

    if action_name == "SetVolume":
        command = device.build_command("set_volume", {"volume": payload.get("volume", 50)})
    elif action_name == "AdjustVolume":
        # Positive = up, negative = down
        delta = payload.get("volume", 0)
        action = "volume_up" if delta > 0 else "volume_down"
        # Send repeated commands for the delta amount
        for _ in range(abs(delta)):
            command = device.build_command(action, {})
            publish_command(endpoint_id, command)
        return build_response(header, endpoint_id)
    elif action_name == "SetMute":
        command = device.build_command("mute", {})
    else:
        return build_response(header, endpoint_id, error="INVALID_DIRECTIVE")

    publish_command(endpoint_id, command)
    return build_response(header, endpoint_id)
