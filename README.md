# Alexa TV Control Skill

Voice-control Coocaa and MiTV Android TVs via Alexa, using a GL.iNet Mango router as a local bridge.

## Architecture

```
User Voice → Alexa → AWS Lambda → AWS IoT Core (MQTT) → Mango Router → ADB → TVs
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
├── bridge/                      # Runs on Mango router
│   ├── bridge.sh                # MQTT subscriber → command dispatcher
│   ├── bridge.conf              # MQTT/cert config (edit after AWS setup)
│   ├── install.sh               # One-shot Mango setup script
│   └── devices/android_tv.sh    # ADB command executor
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
| New TV type | `lambda/devices/` | Subclass `BaseDevice`, register in `registry.py:DEVICE_TYPES`, add bridge script |
| New capability | `lambda/handlers/` | Add handler file, register in `lambda_function.py:HANDLERS` |
| New bridge protocol | `bridge/devices/` | Add script, add case in `bridge.sh:dispatch_command` |
| New bridge hardware | `bridge/` | Only `install.sh` changes; `bridge.sh` is portable POSIX shell |

## Setup Order

1. **AWS** (Lambda + IoT Core) → [docs/setup-aws.md](docs/setup-aws.md)
2. **Alexa skill + Account Linking** → [docs/setup-alexa.md](docs/setup-alexa.md)
3. **Mango router** → [docs/setup-mango.md](docs/setup-mango.md)

Update [config/devices.json](config/devices.json) with your TV IPs before setting up the Mango bridge.

**Important:** Account Linking via Login with Amazon is required for Smart Home skills, even for personal use. See setup-alexa.md for details.

## Supported Commands

| Voice Command | Action |
|---------------|--------|
| "Alexa, turn on Living Room TV" | Power on |
| "Alexa, turn off Bedroom TV" | Power off |
| "Alexa, volume up on Living Room TV" | Volume up |
| "Alexa, mute Bedroom TV" | Mute toggle |
| "Alexa, switch to HDMI 1 on Living Room TV" | Input switch |
| "Alexa, channel up on Bedroom TV" | Channel up |

**Note:** App launching is not yet wired — `Alexa.Launcher` is not a standard Smart Home interface. May be added later.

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
