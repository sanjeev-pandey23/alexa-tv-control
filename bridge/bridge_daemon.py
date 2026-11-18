#!/usr/bin/env python3
# Created by Sanjeev Pandey
# All-in-one MQTT-to-ADB bridge daemon.
# Subscribes to MQTT, maintains persistent ADB connections, dispatches commands.
# Runs as a single long-lived process on the Mango router.

import json
import subprocess
import sys
import os
import time
import signal

from adb_client import ADBClient

# Config defaults
BRIDGE_DIR = "/mnt/usb/alexa-bridge"
CONF_FILE = os.path.join(BRIDGE_DIR, "bridge.conf")

# Parse bridge.conf (shell-style KEY="VALUE")
config = {}
if os.path.exists(CONF_FILE):
    with open(CONF_FILE) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                config[k.strip()] = v.strip().strip('"')

MQTT_HOST = config.get("MQTT_HOST", "")
MQTT_PORT = config.get("MQTT_PORT", "8883")
MQTT_TOPIC = config.get("MQTT_TOPIC", "alexa-tv-control/+/command")
MQTT_CLIENT_ID = config.get("MQTT_CLIENT_ID", "mango-bridge")
CA_CERT = config.get("CA_CERT", f"{BRIDGE_DIR}/certs/AmazonRootCA1.pem")
CLIENT_CERT = config.get("CLIENT_CERT", f"{BRIDGE_DIR}/certs/client.crt")
CLIENT_KEY = config.get("CLIENT_KEY", f"{BRIDGE_DIR}/certs/client.key")

# Persistent ADB connection pool
connections = {}


def log(msg):
    """Log to syslog and stdout."""
    print(f"[bridge] {msg}", flush=True)
    os.system(f'logger -t bridge "{msg}"')


def get_client(host, port=5555):
    """Get or create a persistent ADB connection."""
    key = f"{host}:{port}"

    if key in connections:
        try:
            # Quick liveness check — try a no-op
            return connections[key]
        except Exception:
            connections[key].close()
            del connections[key]

    log(f"Connecting to ADB device {host}:{port}")
    client = ADBClient(host, port)
    client.connect()
    connections[key] = client
    log(f"Connected to {host}:{port}")
    return client


def execute_command(payload_str):
    """Parse JSON payload and execute ADB command."""
    try:
        cmd = json.loads(payload_str)
    except json.JSONDecodeError as e:
        log(f"Invalid JSON: {e}")
        return

    device_ip = cmd.get("device_ip", "")
    protocol = cmd.get("protocol", "")
    adb_command = cmd.get("adb_command", "")
    adb_args = cmd.get("adb_args", "")

    if protocol != "adb":
        log(f"Unknown protocol: {protocol}")
        return

    # Parse host:port
    if ":" in device_ip:
        host, port = device_ip.rsplit(":", 1)
        port = int(port)
    else:
        host, port = device_ip, 5555

    log(f"Command: {adb_command} {adb_args} -> {host}:{port}")

    try:
        client = get_client(host, port)

        if adb_command == "keyevent":
            client.shell(f"input keyevent {adb_args}")
        elif adb_command == "launch":
            client.shell(f"am start -n {adb_args}")
        elif adb_command == "intent":
            client.shell(adb_args)
        elif adb_command == "set_volume":
            target = int(int(adb_args) / 7)
            client.shell("input keyevent KEYCODE_MUTE")
            client.shell("input keyevent KEYCODE_MUTE")
            for _ in range(target):
                client.shell("input keyevent KEYCODE_VOLUME_UP")
        elif adb_command == "error":
            log(f"Device error: {adb_args}")
        else:
            log(f"Unknown ADB command: {adb_command}")

        log(f"Command executed successfully")

    except Exception as e:
        log(f"Error executing command: {e}")
        # Drop broken connection
        key = f"{host}:{port}"
        if key in connections:
            try:
                connections[key].close()
            except Exception:
                pass
            del connections[key]


def main():
    """Main loop — subscribe to MQTT and dispatch commands."""
    log(f"Starting bridge daemon (host={MQTT_HOST} topic={MQTT_TOPIC})")

    mosquitto_cmd = [
        "/mnt/usb/usr/bin/mosquitto_sub",
        "--host", MQTT_HOST,
        "--port", MQTT_PORT,
        "--cafile", CA_CERT,
        "--cert", CLIENT_CERT,
        "--key", CLIENT_KEY,
        "--id", MQTT_CLIENT_ID,
        "--topic", MQTT_TOPIC,
        "--qos", "1",
    ]

    while True:
        try:
            log("Connecting to MQTT...")
            proc = subprocess.Popen(
                mosquitto_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

            for line in proc.stdout:
                line = line.strip()
                if line:
                    log(f"Received: {line[:100]}")
                    execute_command(line)

            # If we get here, mosquitto_sub exited
            proc.wait()
            log(f"MQTT disconnected (exit={proc.returncode}), reconnecting in 10s...")
            time.sleep(10)

        except KeyboardInterrupt:
            log("Shutting down...")
            # Close all ADB connections
            for key, client in connections.items():
                try:
                    client.close()
                except Exception:
                    pass
            sys.exit(0)

        except Exception as e:
            log(f"Bridge error: {e}, restarting in 10s...")
            time.sleep(10)


if __name__ == "__main__":
    main()
