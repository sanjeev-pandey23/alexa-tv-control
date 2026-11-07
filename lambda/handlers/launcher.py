# Created by Sanjeev Pandey
# Handles Alexa.Launcher — LaunchTarget (open apps by name).

from handlers.response import build_response, publish_command
from devices.registry import DeviceRegistry


def handle_launcher(request: dict, registry: DeviceRegistry) -> dict:
    """Handle app launch directives."""
    directive = request["directive"]
    header = directive["header"]
    endpoint_id = directive["endpoint"]["endpointId"]
    payload = directive.get("payload", {})

    device = registry.get_device(endpoint_id)
    if not device:
        return build_response(header, endpoint_id, error="NO_SUCH_ENDPOINT")

    # Alexa sends the app name as the "identifier" or "name"
    app_name = payload.get("identifier", payload.get("name", ""))
    command = device.build_command("launch_app", {"app": app_name})
    publish_command(endpoint_id, command)

    return build_response(header, endpoint_id)
