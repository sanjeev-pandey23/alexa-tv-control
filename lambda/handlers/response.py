# Created by Sanjeev Pandey
# Shared response builder and MQTT publisher for all handlers.

import json
import os
import uuid
from datetime import datetime, timezone

import boto3

# AWS IoT MQTT endpoint — set via Lambda environment variable
IOT_ENDPOINT = os.environ.get("IOT_ENDPOINT", "")
MQTT_TOPIC_PREFIX = os.environ.get("MQTT_TOPIC_PREFIX", "alexa-tv-control")

# Lazy-init IoT client
_iot_client = None


def _get_iot_client():
    global _iot_client
    if _iot_client is None:
        _iot_client = boto3.client(
            "iot-data", endpoint_url=f"https://{IOT_ENDPOINT}"
        )
    return _iot_client


def publish_command(device_id: str, command: dict):
    """Publish a command to the MQTT topic for the bridge to pick up."""
    topic = f"{MQTT_TOPIC_PREFIX}/{device_id}/command"
    payload = json.dumps(command)
    _get_iot_client().publish(topic=topic, qos=1, payload=payload)


def build_response(
    header: dict,
    endpoint_id: str,
    properties: list = None,
    error: str = None,
) -> dict:
    """Build a standard Alexa Smart Home response."""
    if error:
        return {
            "event": {
                "header": {
                    "namespace": "Alexa",
                    "name": "ErrorResponse",
                    "messageId": str(uuid.uuid4()),
                    "payloadVersion": "3",
                },
                "endpoint": {"endpointId": endpoint_id},
                "payload": {"type": error, "message": error},
            }
        }

    now = datetime.now(timezone.utc).isoformat()
    context_properties = []
    for prop in (properties or []):
        context_properties.append(
            {
                "namespace": prop["namespace"],
                "name": prop["name"],
                "value": prop["value"],
                "timeOfSample": now,
                "uncertaintyInMilliseconds": 500,
            }
        )

    return {
        "event": {
            "header": {
                "namespace": "Alexa",
                "name": "Response",
                "messageId": str(uuid.uuid4()),
                "correlationToken": header.get("correlationToken", ""),
                "payloadVersion": "3",
            },
            "endpoint": {"endpointId": endpoint_id},
            "payload": {},
        },
        "context": {"properties": context_properties},
    }
