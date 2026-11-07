# Created by Sanjeev Pandey
# Handles Alexa.InputController — SelectInput.

from handlers.response import build_response, publish_command
from devices.registry import DeviceRegistry


def handle_input(request: dict, registry: DeviceRegistry) -> dict:
    """Handle input selection directives (HDMI1, HDMI2, etc.)."""
    directive = request["directive"]
    header = directive["header"]
    endpoint_id = directive["endpoint"]["endpointId"]
    payload = directive.get("payload", {})

    device = registry.get_device(endpoint_id)
    if not device:
        return build_response(header, endpoint_id, error="NO_SUCH_ENDPOINT")

    input_name = payload.get("input", "")
    command = device.build_command("select_input", {"input": input_name})
    publish_command(endpoint_id, command)

    return build_response(
        header,
        endpoint_id,
        properties=[
            {
                "namespace": "Alexa.InputController",
                "name": "input",
                "value": input_name,
            }
        ],
    )
