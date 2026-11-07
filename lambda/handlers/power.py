# Created by Sanjeev Pandey
# Handles Alexa.PowerController — TurnOn / TurnOff.

from handlers.response import build_response, publish_command
from devices.registry import DeviceRegistry


def handle_power(request: dict, registry: DeviceRegistry) -> dict:
    """Handle power on/off directives."""
    directive = request["directive"]
    header = directive["header"]
    endpoint_id = directive["endpoint"]["endpointId"]
    action_name = header["name"]  # TurnOn or TurnOff

    device = registry.get_device(endpoint_id)
    if not device:
        return build_response(header, endpoint_id, error="NO_SUCH_ENDPOINT")

    action = "power_on" if action_name == "TurnOn" else "power_off"
    command = device.build_command(action, {})
    publish_command(endpoint_id, command)

    power_state = "ON" if action_name == "TurnOn" else "OFF"
    return build_response(
        header,
        endpoint_id,
        properties=[
            {
                "namespace": "Alexa.PowerController",
                "name": "powerState",
                "value": power_state,
            }
        ],
    )
