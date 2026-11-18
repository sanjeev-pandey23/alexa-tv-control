#!/bin/sh
# Created by Sanjeev Pandey
# MQTT-to-ADB bridge — Python-based ADB, runs on Mango router.
# Uses pure-Python ADB client (no daemon needed).

export PATH="/mnt/usb/usr/bin:/mnt/usb/usr/sbin:$PATH"
export LD_LIBRARY_PATH="/mnt/usb/usr/lib:$LD_LIBRARY_PATH"
export PYTHONPATH="/mnt/usb/usr/lib/python3.10/site-packages:$PYTHONPATH"

BRIDGE_DIR="/mnt/usb/alexa-bridge"
CONFIG_FILE="${BRIDGE_DIR}/bridge.conf"
PYTHON="/mnt/usb/usr/bin/python3.10"

# Defaults
MQTT_HOST=""
MQTT_PORT=8883
MQTT_TOPIC="alexa-tv-control/+/command"
MQTT_CLIENT_ID="mango-bridge"
CA_CERT="${BRIDGE_DIR}/certs/AmazonRootCA1.pem"
CLIENT_CERT="${BRIDGE_DIR}/certs/client.crt"
CLIENT_KEY="${BRIDGE_DIR}/certs/client.key"

# Load config
if [ -f "$CONFIG_FILE" ]; then
    . "$CONFIG_FILE"
fi

logger -t "bridge" "Starting Python MQTT-ADB bridge (host=$MQTT_HOST topic=$MQTT_TOPIC)"

# Subscribe to MQTT and dispatch commands via Python ADB client
mosquitto_sub \
    --host "$MQTT_HOST" \
    --port "$MQTT_PORT" \
    --cafile "$CA_CERT" \
    --cert "$CLIENT_CERT" \
    --key "$CLIENT_KEY" \
    --id "$MQTT_CLIENT_ID" \
    --topic "$MQTT_TOPIC" \
    --qos 1 | while read -r line; do
        logger -t "bridge" "Received: $line"
        $PYTHON "${BRIDGE_DIR}/dispatch.py" "$line" 2>&1 | logger -t "bridge"
    done
