# Architecture

## Overview

```
User Voice → Alexa → AWS Lambda → AWS IoT Core (MQTT) → Mango Router → ADB → TVs
```

## Components

| Component | Location | Purpose |
|-----------|----------|---------|
| Lambda | `lambda/` | Alexa Smart Home skill backend — parses directives, publishes MQTT commands |
| Bridge daemon | `bridge/bridge_daemon.py` | Python process on Mango router — subscribes to MQTT, maintains persistent ADB connections to TVs |
| ADB client | `bridge/adb_client.py` | Pure-Python ADB wire-protocol client with custom RSA auth — no binary or daemon required |
| Dispatcher | `bridge/dispatch.py` | Routes decoded MQTT commands to the appropriate ADB action |
| Config | `config/` | Shared device definitions (IPs, capabilities, apps) |

## Data Flow

1. User says "Alexa, turn on Living Room TV"
2. Alexa invokes Lambda with a `PowerController.TurnOn` directive
3. Lambda looks up device in registry, builds an ADB command payload
4. Lambda publishes to MQTT topic `alexa-tv-control/coocaa-living-room/command`
5. `bridge_daemon.py` on the Mango receives the message and parses the JSON payload
6. `dispatch.py` resolves the action; `adb_client.py` sends the ADB command over the existing TCP connection to the TV (port 5555)

The ADB connection is established once at daemon startup (after RSA key auth) and kept open. This avoids repeated authorization prompts and reduces per-command latency.

## Extensibility Points

| What | Where | How |
|------|-------|-----|
| New TV type | `lambda/devices/` | Subclass `BaseDevice`, register in `registry.py:DEVICE_TYPES` |
| New capability | `lambda/handlers/` | Add handler, register in `lambda_function.py:HANDLERS` |
| New bridge protocol | `bridge/` | Add Python module, add case in `dispatch.py` |
| New bridge hardware | `bridge/` | Replace `install.sh`; `bridge_daemon.py` runs on any Linux with Python 3.10+ |
