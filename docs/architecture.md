# Architecture

## Overview

```
User Voice → Alexa → AWS Lambda → AWS IoT Core (MQTT) → Mango Router → ADB → TVs
```

## Components

| Component | Location | Purpose |
|-----------|----------|---------|
| Lambda | `lambda/` | Alexa Smart Home skill backend — parses directives, publishes MQTT commands |
| Bridge | `bridge/` | Runs on Mango router — subscribes to MQTT, executes ADB commands on TVs |
| Config | `config/` | Shared device definitions (IPs, capabilities, apps) |

## Data Flow

1. User says "Alexa, turn on Living Room TV"
2. Alexa invokes Lambda with a `PowerController.TurnOn` directive
3. Lambda looks up device in registry, builds an ADB command payload
4. Lambda publishes to MQTT topic `alexa-tv-control/coocaa-living-room/command`
5. Mango bridge receives message, parses JSON, calls `execute_adb_command`
6. Bridge runs `adb -s 192.168.8.100:5555 shell input keyevent KEYCODE_POWER`

## Extensibility Points

| What | Where | How |
|------|-------|-----|
| New TV type | `lambda/devices/` | Subclass `BaseDevice`, register in `registry.py:DEVICE_TYPES` |
| New capability | `lambda/handlers/` | Add handler, register in `lambda_function.py:HANDLERS` |
| New bridge protocol | `bridge/devices/` | Add script, add case in `bridge.sh:dispatch_command` |
| New bridge hardware | `bridge/` | Replace `install.sh`; bridge.sh is portable POSIX shell |
