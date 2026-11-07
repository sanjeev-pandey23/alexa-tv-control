#!/bin/sh
# Created by Sanjeev Pandey
# Main MQTT-to-ADB bridge — runs on the Mango router.
# Subscribes to MQTT topics and dispatches commands to device-specific scripts.

# Load config
BRIDGE_DIR="$(cd "$(dirname "$0")" && pwd)"
CONFIG_FILE="${BRIDGE_DIR}/bridge.conf"

# Defaults
MQTT_HOST=""
MQTT_PORT=8883
MQTT_TOPIC="alexa-tv-control/+/command"
MQTT_CLIENT_ID="mango-bridge"
CA_CERT="/etc/ssl/certs/ca-certificates.crt"
CLIENT_CERT="${BRIDGE_DIR}/certs/client.crt"
CLIENT_KEY="${BRIDGE_DIR}/certs/client.key"

# Load overrides from config file
if [ -f "$CONFIG_FILE" ]; then
    . "$CONFIG_FILE"
fi

# Source device handlers
# EXTENSIBILITY: Add new device scripts here
. "${BRIDGE_DIR}/devices/android_tv.sh"

# Route a command to the correct device handler based on protocol
dispatch_command() {
    local payload="$1"

    # Parse JSON fields using lightweight jsonfilter (available on OpenWrt)
    local protocol=$(echo "$payload" | jsonfilter -e '@.protocol')
    local device_ip=$(echo "$payload" | jsonfilter -e '@.device_ip')
    local adb_command=$(echo "$payload" | jsonfilter -e '@.adb_command')
    local adb_args=$(echo "$payload" | jsonfilter -e '@.adb_args')

    logger -t "bridge" "Command: protocol=$protocol device=$device_ip cmd=$adb_command"

    # EXTENSIBILITY: Add new protocol handlers here (e.g., websocket, rest)
    case "$protocol" in
        adb)
            execute_adb_command "$device_ip" "$adb_command" "$adb_args"
            ;;
        *)
            logger -t "bridge" "Unknown protocol: $protocol"
            ;;
    esac
}

# Main loop — subscribe to MQTT and process commands
logger -t "bridge" "Starting MQTT bridge (host=$MQTT_HOST topic=$MQTT_TOPIC)"

mosquitto_sub \
    --host "$MQTT_HOST" \
    --port "$MQTT_PORT" \
    --cafile "$CA_CERT" \
    --cert "$CLIENT_CERT" \
    --key "$CLIENT_KEY" \
    --id "$MQTT_CLIENT_ID" \
    --topic "$MQTT_TOPIC" \
    --qos 1 | while read -r line; do
        dispatch_command "$line"
    done
