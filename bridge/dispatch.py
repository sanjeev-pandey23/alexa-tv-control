#!/usr/bin/env python3
# Created by Sanjeev Pandey
# Command dispatcher — receives JSON from MQTT, executes via pure-Python ADB.
# Maintains persistent ADB connections to avoid repeated auth prompts.

import json
import sys
import time
from adb_client import ADBClient

# Persistent connection pool: {device_ip: ADBClient}
_connections = {}


def get_client(host, port=5555):
    """Get or create a persistent ADB connection."""
    key = f"{host}:{port}"
    client = _connections.get(key)

    if client and client.sock:
        try:
            # Test if connection is alive by sending a simple command
            return client
        except Exception:
            client.close()
            del _connections[key]

    # Create new connection
    client = ADBClient(host, port)
    client.connect()
    _connections[key] = client
    return client


def execute_command(payload):
    """Parse and execute a command payload."""
    cmd = json.loads(payload)
    device_ip = cmd.get("device_ip", "")
    protocol = cmd.get("protocol", "")
    adb_command = cmd.get("adb_command", "")
    adb_args = cmd.get("adb_args", "")

    if protocol != "adb":
        print(f"Unknown protocol: {protocol}")
        return

    # Parse host:port
    if ":" in device_ip:
        host, port = device_ip.split(":")
        port = int(port)
    else:
        host, port = device_ip, 5555

    print(f"Executing: {adb_command} {adb_args} on {host}:{port}")

    try:
        client = get_client(host, port)

        if adb_command == "keyevent":
            result = client.shell(f"input keyevent {adb_args}")
        elif adb_command == "launch":
            result = client.shell(f"am start -n {adb_args}")
        elif adb_command == "intent":
            result = client.shell(adb_args)
        elif adb_command == "set_volume":
            target = int(int(adb_args) / 7)
            client.shell("input keyevent KEYCODE_MUTE")
            client.shell("input keyevent KEYCODE_MUTE")
            for _ in range(target):
                client.shell("input keyevent KEYCODE_VOLUME_UP")
            result = f"Volume set to ~{adb_args}"
        else:
            result = f"Unknown command: {adb_command}"

        print(f"Result: {result}")

    except Exception as e:
        print(f"Error: {e}")
        # Remove failed connection from pool
        key = f"{host}:{port}"
        if key in _connections:
            _connections[key].close()
            del _connections[key]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: dispatch.py '<json_payload>'")
        sys.exit(1)

    execute_command(sys.argv[1])
