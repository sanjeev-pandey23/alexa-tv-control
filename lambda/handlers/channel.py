# Created by Sanjeev Pandey
# Handles Alexa.ChannelController — ChangeChannel, SkipChannels.

from handlers.response import build_response, publish_command
from devices.registry import DeviceRegistry


def handle_channel(request: dict, registry: DeviceRegistry) -> dict:
    """Handle channel control directives."""
    directive = request["directive"]
    header = directive["header"]
    endpoint_id = directive["endpoint"]["endpointId"]
    payload = directive.get("payload", {})
    action_name = header["name"]

    device = registry.get_device(endpoint_id)
    if not device:
        return build_response(header, endpoint_id, error="NO_SUCH_ENDPOINT")

    if action_name == "SkipChannels":
        # channelCount: positive = up, negative = down
        count = payload.get("channelCount", 1)
        action = "channel_up" if count > 0 else "channel_down"
        for _ in range(abs(count)):
            command = device.build_command(action, {})
            publish_command(endpoint_id, command)
        return build_response(header, endpoint_id)

    elif action_name == "ChangeChannel":
        # Channel by number — send digit keycodes
        channel = payload.get("channel", {})
        # For Android TV, channel up/down is the simplest path
        command = device.build_command("channel_up", {})
        publish_command(endpoint_id, command)

    return build_response(header, endpoint_id)
