# Mango Router Setup

## Prerequisites

- GL.iNet Mango (GL-MT300N-V2) with stock firmware
- USB flash drive formatted as **ext4** (see warning below)
- SSH access to router (default: `ssh root@192.168.8.1`, password on the label)
- Python 3.10+ installed on the USB (the bridge is pure Python — no ADB binary needed)

> **NTFS/FAT32 warning**: Do not use a NTFS or FAT32 USB drive. opkg cannot create
> symlinks on these filesystems, which breaks `mosquitto_sub` (missing `libcjson.so.1`)
> and pip. Only ext4 (or another Linux-native filesystem) works correctly.

## 1. Prepare USB Drive

Format as ext4 and mount (from Mango SSH):

```bash
# Format (destructive — back up first)
mkfs.ext4 /dev/sda1

# Mount
mkdir -p /mnt/usb
mount /dev/sda1 /mnt/usb

# Auto-mount on boot
uci set fstab.usb=mount
uci set fstab.usb.target=/mnt/usb
uci set fstab.usb.device=/dev/sda1
uci set fstab.usb.enabled=1
uci commit fstab
```

## 2. Create Directory Structure on USB

```bash
mkdir -p /mnt/usb/alexa-bridge/certs
mkdir -p /mnt/usb/alexa-bridge/adb_keys
```

## 3. Copy Bridge Files

From your machine:

```bash
scp bridge/bridge_daemon.py root@192.168.8.1:/mnt/usb/alexa-bridge/
scp bridge/adb_client.py    root@192.168.8.1:/mnt/usb/alexa-bridge/
scp bridge/dispatch.py      root@192.168.8.1:/mnt/usb/alexa-bridge/
scp bridge/bridge.conf      root@192.168.8.1:/mnt/usb/alexa-bridge/
```

## 4. Copy AWS IoT Certificates

```bash
scp certs/AmazonRootCA1.pem root@192.168.8.1:/mnt/usb/alexa-bridge/certs/
scp certs/client.crt        root@192.168.8.1:/mnt/usb/alexa-bridge/certs/
scp certs/client.key        root@192.168.8.1:/mnt/usb/alexa-bridge/certs/
```

## 5. Configure Bridge

SSH into the Mango and edit `/mnt/usb/alexa-bridge/bridge.conf`:
- Set `MQTT_HOST` to your AWS IoT endpoint

## 6. Enable ADB on TVs

On each TV:
1. Settings → About → tap **Build Number** 7 times
2. Settings → Developer Options → **ADB Debugging** → ON
3. Settings → Developer Options → **ADB over network** → ON
4. Note the IP shown (must be on the same LAN as the Mango)

## 7. Authorize ADB (first run)

The bridge uses a pure-Python ADB client (`adb_client.py`) — there is no `adb` binary or server daemon. On first run, `bridge_daemon.py` generates an RSA key pair in `/mnt/usb/alexa-bridge/adb_keys/` and connects to each TV over TCP port 5555.

Each TV will show an authorization prompt. Accept it once per TV. The key is stored persistently on the USB drive, so you will not be prompted again after a reboot.

```bash
# Start the daemon to trigger the initial auth prompt
python3 /mnt/usb/alexa-bridge/bridge_daemon.py
# Watch the TV screen and tap "Allow" when the prompt appears
# Then Ctrl-C and use the init.d service going forward
```

## 8. Install and Start the Init.d Service

```bash
scp bridge/install.sh root@192.168.8.1:/tmp/
ssh root@192.168.8.1 "sh /tmp/install.sh"
/etc/init.d/alexa-bridge enable
/etc/init.d/alexa-bridge start
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `libcjson.so.1: not found` on mosquitto_sub | USB is NTFS/FAT32 — reformat as ext4 |
| Overlay filesystem full, writes to /etc fail | Run `pip cache purge`; remove stale files from `/overlay/upper` |
| TV shows auth prompt every restart | ADB keys are in `/tmp` — move them to `/mnt/usb/alexa-bridge/adb_keys/` |
| MQTT connection fails | Check certs exist, endpoint is correct, port 8883 is reachable |
| TV not responding | Check `bridge_daemon.py` logs via `logread -e bridge`; verify TV ADB IP |
| Bridge not starting | `logread -e bridge` for logs; ensure Python 3.10+ is on PATH |

## Reverting

```bash
/etc/init.d/alexa-bridge stop
/etc/init.d/alexa-bridge disable
rm /etc/init.d/alexa-bridge
opkg remove mosquitto-client-ssl
# Optionally remove Python and USB contents:
umount /mnt/usb
# Router is back to original state; factory reset via hardware button always available
```
