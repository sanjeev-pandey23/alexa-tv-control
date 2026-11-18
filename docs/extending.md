# Extending the Solution

## Adding a New TV Type (e.g., LG webOS)

### 1. Lambda — Device Module

Create `lambda/devices/lg_webos.py`:

```python
from .base import BaseDevice

class LGWebOSDevice(BaseDevice):
    def get_control_protocol(self) -> str:
        return "websocket"

    def build_command(self, action: str, payload: dict) -> dict:
        # Build LG-specific commands (uses WebSocket, not ADB)
        ...
```

### 2. Lambda — Register

In `lambda/devices/registry.py`:

```python
from .lg_webos import LGWebOSDevice

DEVICE_TYPES = {
    "android_tv": AndroidTVDevice,
    "lg_webos": LGWebOSDevice,  # Add here
}
```

### 3. Config — Add Device

In `config/devices.json`:

```json
{
    "id": "lg-living-room",
    "type": "lg_webos",
    "ip": "192.168.8.102",
    ...
}
```

### 4. Bridge — Protocol Handler

The bridge is Python-based. Create a new Python module for the protocol (e.g., `bridge/devices/lg_webos.py`) and register it in `bridge/dispatch.py`.

For ADB-based devices, `adb_client.py` handles the wire protocol directly — no shell ADB binary or server daemon is involved. Any new Android TV type can reuse `adb_client.py` as-is; just add the appropriate keyevent or shell command mapping.

For non-ADB protocols (e.g., WebSocket for LG webOS), implement a Python client and add the dispatch case to `dispatch.py`:

```python
# In dispatch.py
elif protocol == "websocket":
    await execute_webos_command(device_ip, action, args)
```

> Note: shell scripts (`.sh`) are no longer used for device control. All bridge logic is Python.

## Switching Bridge Hardware

The bridge daemon (`bridge_daemon.py`) requires Python 3.10+ and the `paho-mqtt` library. It is not tied to the Mango — it runs on any Linux platform.

| Platform | What Changes |
|----------|-------------|
| Raspberry Pi | New `install.sh` using `apt`; same `bridge_daemon.py` |
| Docker | Add `Dockerfile`; `bridge_daemon.py` as entrypoint |
| NAS (Synology) | Use Docker approach |
| Any OpenWrt router | Same `install.sh`, adjust USB path if needed |

Only `install.sh` is hardware-specific. `bridge_daemon.py`, `adb_client.py`, and `dispatch.py` are portable.

## Adding Capabilities

1. Create handler in `lambda/handlers/` (follow existing pattern)
2. Register namespace in `lambda/lambda_function.py:HANDLERS`
3. Add capability to device's `get_discovery_response` in `lambda/devices/base.py`
4. Add bridge command handling if needed
