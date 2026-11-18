# Created by Sanjeev Pandey
# Handles Alexa.PlaybackController — Play, Pause, Stop, Rewind, FastForward, Next, Previous.

from handlers.response import build_response, publish_command
from devices.registry import DeviceRegistry

# Map Alexa directive names to device actions
PLAYBACK_ACTIONS = {
    "Play": "play",
    "Pause": "pause",
    "Stop": "stop",
    "FastForward": "fast_forward",
    "Rewind": "rewind",
    "Next": "next",
    "Previous": "previous",
    "StartOver": "play",
}


def handle_playback(request: dict, registry: DeviceRegistry) -> dict:
    """Handle playback control directives."""
    directive = request["directive"]
    header = directive["header"]
    endpoint_id = directive["endpoint"]["endpointId"]
    action_name = header["name"]

    device = registry.get_device(endpoint_id)
    if not device:
        return build_response(header, endpoint_id, error="NO_SUCH_ENDPOINT")

    action = PLAYBACK_ACTIONS.get(action_name, "play_pause")
    command = device.build_command(action, {})
    publish_command(endpoint_id, command)

    return build_response(header, endpoint_id)
