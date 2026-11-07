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

Create `bridge/devices/lg_webos.sh` (or `.py` if the bridge hardware supports it).

In `bridge/bridge.sh`, add to `dispatch_command`:

```sh
websocket)
    execute_webos_command "$device_ip" "$adb_command" "$adb_args"
    ;;
```

## Switching Bridge Hardware

The bridge is POSIX shell — portable to any Linux device. To switch from Mango to another platform:

| Platform | What Changes |
|----------|-------------|
| Raspberry Pi | New `install.sh` using `apt`; same `bridge.sh` |
| Docker | Add `Dockerfile`; same `bridge.sh` as entrypoint |
| NAS (Synology) | Use Docker approach |
| Any OpenWrt router | Same `install.sh`, adjust USB path if needed |

Only `install.sh` is hardware-specific. `bridge.sh` and device scripts are reusable.

## Adding Capabilities

1. Create handler in `lambda/handlers/` (follow existing pattern)
2. Register namespace in `lambda/lambda_function.py:HANDLERS`
3. Add capability to device's `get_discovery_response` in `lambda/devices/base.py`
4. Add bridge command handling if needed
