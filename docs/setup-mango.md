# Mango Router Setup

## Prerequisites

- GL.iNet Mango (GL-MT300N-V2) with stock firmware
- USB flash drive (any size, FAT32 or ext4 formatted)
- SSH access to router (default: `ssh root@192.168.8.1`, password on the label)

## 1. Prepare USB Drive

Format and mount (from Mango SSH):

```bash
# If drive needs formatting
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

## 2. Copy Bridge Files

From your machine:

```bash
scp -r bridge/* root@192.168.8.1:/tmp/bridge-install/
```

## 3. Run Install Script

```bash
ssh root@192.168.8.1
cd /tmp/bridge-install
sh install.sh
```

## 4. Copy AWS IoT Certificates

```bash
scp certs/AmazonRootCA1.pem root@192.168.8.1:/mnt/usb/alexa-bridge/certs/
scp certs/client.crt root@192.168.8.1:/mnt/usb/alexa-bridge/certs/
scp certs/client.key root@192.168.8.1:/mnt/usb/alexa-bridge/certs/
```

## 5. Configure Bridge

SSH into Mango and edit `/mnt/usb/alexa-bridge/bridge.conf`:
- Set `MQTT_HOST` to your AWS IoT endpoint

## 6. Enable ADB on TVs

On each TV:
1. Settings → About → tap **Build Number** 7 times
2. Settings → Developer Options → **ADB Debugging** → ON
3. Settings → Developer Options → **ADB over network** → ON
4. Note the IP shown

## 7. Pair ADB

```bash
adb connect 192.168.8.100:5555   # Coocaa
adb connect 192.168.8.101:5555   # MiTV
# Accept the prompt on each TV screen
```

## 8. Start Bridge

```bash
/etc/init.d/alexa-bridge start
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `adb: not found` | `export PATH=/mnt/usb/usr/bin:$PATH` |
| MQTT connection fails | Check certs exist, endpoint correct, port 8883 open |
| TV not responding | `adb devices` — check TV is listed, re-pair if needed |
| Bridge not starting | `logread -e bridge` for logs |

## Reverting

```bash
/etc/init.d/alexa-bridge stop
/etc/init.d/alexa-bridge disable
rm /etc/init.d/alexa-bridge
opkg remove mosquitto-client-ssl adb
umount /mnt/usb
# Router is back to original state
```
