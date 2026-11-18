# Alexa TV Control Skill

Voice-control Coocaa and MiTV Android TVs via Alexa, using a GL.iNet Mango router as a local bridge.

## Architecture

```
                          ┌─────── AWS Cloud ────────────────────────────┐
                          │                                              │
┌──────────┐    ┌─────────┴───┐    ┌──────────────┐    ┌──────────────┐ │
│ Echo Dot │───>│ Alexa Cloud │───>│  AWS Lambda   │───>│ AWS IoT Core │ │
│ (Voice)  │    │(Smart Home) │    │ (Python 3.12) │    │(MQTT Broker) │ │
└──────────┘    └─────────────┘    └──────────────┘    └──────┬───────┘ │
                          │                                    │        │
                          └────────────────────────────────────┼────────┘
                                                               │
                        Mango connects outbound to AWS ───────>│
                        (<iot-endpoint>.iot.eu-west-1.amazonaws.com)
                        MQTT over TLS, port 8883               │
                        (no port forwarding needed)            │
                                                               │
                          ┌─────── Home Network ───────────────┼────────┐
                          │                                    │        │
┌──────────┐    ┌─────────┴───┐    ┌───────────────────────────┴──────┐ │
│ Coocaa   │<───│ ADB over TCP│<───│  GL.iNet Mango Router           │ │
│ TV       │    │ (port 5555) │    │  bridge_daemon.py (Python 3.10) │ │
└──────────┘    │             │    │  ┌─ mosquitto_sub (MQTT sub)    │ │
┌──────────┐    │             │    │  ├─ adb_client.py (Python ADB)  │ │
│ MiTV     │<───│             │    │  └─ persistent TCP connections  │ │
│          │    │             │    │  USB (ext4): scripts, certs,    │ │
└──────────┘    └─────────────┘    │  keys, Python, packages        │ │
                          │        └────────────────────────────────┘ │
                          └──────────────────────────────────────────-┘
```

## Structure

```
alexa-skill/
├── config/devices.json          # Device definitions (IPs, apps, capabilities)
├── lambda/                      # AWS Lambda (Alexa Smart Home skill)
│   ├── lambda_function.py       # Entry point — routes directives to handlers
│   ├── devices/                 # Extensible device abstraction
│   │   ├── base.py              # Abstract base class (subclass for new TV types)
│   │   ├── android_tv.py        # ADB-based Android TV implementation
│   │   └── registry.py          # Type→class mapping (add new types here)
│   └── handlers/                # One handler per Alexa capability
│       ├── power.py             # Power on/off
│       ├── volume.py            # Volume up/down/mute/set
│       ├── input_controller.py  # HDMI / input switching
│       ├── channel.py           # Channel up/down
│       ├── launcher.py          # App launching
│       └── response.py          # Shared MQTT publisher + response builder
├── bridge/                      # Runs on Mango router (USB at /mnt/usb/alexa-bridge/)
│   ├── bridge_daemon.py         # Python daemon: MQTT subscriber + persistent ADB connections
│   ├── adb_client.py            # Pure-Python ADB client (no daemon; custom RSA auth)
│   ├── dispatch.py              # Command routing logic
│   ├── bridge.conf              # MQTT/cert config (edit after AWS setup)
│   ├── install.sh               # One-shot Mango setup script
│   └── adb_keys/                # Persistent ADB auth keys (stored on USB, not /tmp)
└── docs/
    ├── architecture.md          # System overview + data flow
    ├── setup-aws.md             # Lambda + IoT Core setup steps
    ├── setup-alexa.md           # Alexa Developer Console steps
    ├── setup-mango.md           # Router setup + troubleshooting + reverting
    └── extending.md             # How to add new TV types, protocols, hardware
```

## Extensibility Touchpoints

| What | Where | How |
|------|-------|-----|
| New TV type | `lambda/devices/` | Subclass `BaseDevice`, register in `registry.py:DEVICE_TYPES`, add Python ADB handler |
| New capability | `lambda/handlers/` | Add handler file, register in `lambda_function.py:HANDLERS` |
| New bridge protocol | `bridge/` | Add Python module, add case in `dispatch.py` |
| New bridge hardware | `bridge/` | Only `install.sh` changes; `bridge_daemon.py` runs anywhere Python 3.10+ is available |

## Setup Order

1. **AWS** (Lambda + IoT Core) → [docs/setup-aws.md](docs/setup-aws.md)
2. **Alexa skill + Account Linking** → [docs/setup-alexa.md](docs/setup-alexa.md)
3. **Mango router** → [docs/setup-mango.md](docs/setup-mango.md)

Update [config/devices.json](config/devices.json) with your TV IPs before setting up the Mango bridge.

**Important:** Account Linking via Login with Amazon is required for Smart Home skills, even for personal use. See setup-alexa.md for details.

## Supported Commands

| Voice Command | Action |
|---------------|--------|
| **Power** | |
| "Alexa, turn on Living Room TV" | Power on |
| "Alexa, turn off Bedroom TV" | Power off |
| **Volume** | |
| "Alexa, volume up on Living Room TV" | Volume up |
| "Alexa, volume down on Living Room TV" | Volume down |
| "Alexa, set volume to 50 on Living Room TV" | Set volume (approximate) |
| "Alexa, mute Living Room TV" | Mute toggle |
| **Playback** | |
| "Alexa, pause Living Room TV" | Pause |
| "Alexa, play Living Room TV" | Play / resume |
| "Alexa, stop Living Room TV" | Stop |
| "Alexa, rewind on Living Room TV" | Rewind |
| "Alexa, fast forward on Living Room TV" | Fast forward |
| "Alexa, next on Living Room TV" | Next track/episode |
| "Alexa, previous on Living Room TV" | Previous track/episode |
| **Input & Channel** | |
| "Alexa, switch to HDMI 1 on Living Room TV" | Input switch |
| "Alexa, channel up on Bedroom TV" | Channel up |
| "Alexa, channel down on Bedroom TV" | Channel down |

## Implementation Notes

These are real issues encountered during the Mango router setup, documented for future reference.

### Mango Router

**NTFS USB breaks opkg symlinks**
opkg packages installed to a NTFS-formatted USB drive cannot create symlinks. This caused `mosquitto_sub` to fail (`libcjson.so.1: not found`) and pip to break silently. Fix: format the USB drive as ext4. FAT32 has the same limitation. Only ext4 (or another Linux-native filesystem) works.

**Overlay filesystem fills up (16 MB flash)**
The Mango has 16 MB of internal flash. The overlay filesystem (`/overlay/upper`) fills quickly if you copy library files there as a workaround for the NTFS issue, or if pip caches packages internally. Writes to `/etc` will start failing when this fills. Fix: clean pip cache (`pip cache purge`) and remove stale nginx/opkg state from `/overlay/upper`.

**ADB daemon fails on MIPS**
The opkg ADB package (`android.5.0.2_r1`) server daemon fails on the Mango's MIPS architecture with "ADB server didn't ACK". Newer opkg ADB packages require glibc dependencies not available on OpenWrt/musl. Fix: `adb_client.py` — a pure-Python ADB client that speaks the ADB wire protocol directly over TCP (port 5555). No daemon needed, no binary dependencies.

**ADB authentication requires a custom RSA key format**
Android's ADB auth rejects standard OpenSSL public keys. ADB uses a custom struct: `n0inv`, modulus words, `rr`, and exponent in little-endian uint32 arrays, base64-encoded. Fix: the custom key format is implemented in `adb_client.py`. Keys are generated once and stored persistently.

**ADB auth prompts on every connection when keys are in /tmp**
`/tmp` is a tmpfs — it is wiped on reboot and between SSH sessions. If ADB keys live there, the TV shows an authorization prompt on every reconnect. Fix: keys are stored on the USB drive at `/mnt/usb/alexa-bridge/adb_keys/`. `bridge_daemon.py` maintains persistent ADB connections so the TV authorizes once and the connection stays open.

## AWS Cost Estimate

For personal/household use (~50 voice commands/day):

| Service | Free Tier (12 months) | After Free Tier |
|---------|----------------------|-----------------|
| **Lambda** | 1M requests + 400K GB-sec/month free | ~$0.01/month (negligible) |
| **AWS IoT Core** | 250K messages/month free | ~$0.05/month at 1,500 msgs/month |
| **CloudWatch Logs** | 5 GB ingest + 5 GB storage free | ~$0.01/month |
| **Total** | **$0.00/month** | **~$0.07/month** |

**Notes:**
- Lambda: each voice command = 1 invocation, ~100ms, 128MB — well within free tier even at heavy use
- IoT Core: each command = 1 MQTT message publish — 1,500 msgs/month is ~50/day
- The persistent MQTT connection from the Mango bridge costs nothing (only messages are billed)
- No data transfer costs — payloads are tiny JSON (<1KB)
- At 500 commands/day (heavy household), post-free-tier cost would still be under $1/month

## Reverting the Mango Router

The setup is fully reversible — see [docs/setup-mango.md](docs/setup-mango.md#reverting) for steps. The Mango's Uboot bootloader is never modified, so a factory reset is always possible via the hardware reset button.
