# Created by Sanjeev Pandey
# Main Lambda entry point for the Alexa Smart Home skill.
# Routes directives to the appropriate handler based on namespace.

import json
import logging
import os

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

from devices.registry import DeviceRegistry
from handlers.discovery import handle_discovery
from handlers.power import handle_power
from handlers.volume import handle_volume
from handlers.input_controller import handle_input
from handlers.channel import handle_channel
from handlers.launcher import handle_launcher
from handlers.playback import handle_playback

# Load device config from bundled file
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config", "devices.json")
registry = DeviceRegistry(config_path=CONFIG_PATH)

# Namespace-to-handler routing table
# EXTENSIBILITY: Add new handlers here when adding capabilities
HANDLERS = {
    "Alexa.Discovery": handle_discovery,
    "Alexa.PowerController": handle_power,
    "Alexa.Speaker": handle_volume,
    "Alexa.InputController": handle_input,
    "Alexa.ChannelController": handle_channel,
    "Alexa.Launcher": handle_launcher,
    "Alexa.PlaybackController": handle_playback,
}


def lambda_handler(event, context):
    """Main entry point — route Alexa directives to handlers."""
    logger.info("REQUEST: %s", json.dumps(event))
    namespace = event["directive"]["header"]["namespace"]

    handler = HANDLERS.get(namespace)
    if handler:
        response = handler(event, registry)
        logger.info("RESPONSE: %s", json.dumps(response))
        return response

    # Unknown namespace — return error
    return {
        "event": {
            "header": {
                "namespace": "Alexa",
                "name": "ErrorResponse",
                "messageId": event["directive"]["header"].get("messageId", ""),
                "payloadVersion": "3",
            },
            "payload": {
                "type": "INVALID_DIRECTIVE",
                "message": f"Unsupported namespace: {namespace}",
            },
        }
    }
