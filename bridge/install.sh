#!/bin/sh
# Created by Sanjeev Pandey
# Mango router setup script — installs dependencies and configures the bridge.
# Run this on the Mango via SSH: sh install.sh

set -e

USB_MOUNT="/mnt/usb"
INSTALL_DIR="${USB_MOUNT}/alexa-bridge"

echo "=== Alexa TV Bridge — Mango Setup ==="

# Step 1: Check USB storage
echo "[1/6] Checking USB storage..."
if ! mount | grep -q "$USB_MOUNT"; then
    echo "ERROR: USB drive not mounted at $USB_MOUNT"
    echo "  1. Insert a USB drive"
    echo "  2. Run: mkdir -p $USB_MOUNT && mount /dev/sda1 $USB_MOUNT"
    exit 1
fi

echo "  USB mounted at $USB_MOUNT ($(df -h $USB_MOUNT | tail -1 | awk '{print $4}') free)"

# Step 2: Configure opkg to install to USB
echo "[2/6] Configuring opkg for USB storage..."
if ! grep -q "dest usb" /etc/opkg.conf 2>/dev/null; then
    echo "dest usb ${USB_MOUNT}" >> /etc/opkg.conf
fi
export PATH="${USB_MOUNT}/usr/bin:${USB_MOUNT}/usr/sbin:$PATH"
export LD_LIBRARY_PATH="${USB_MOUNT}/usr/lib:$LD_LIBRARY_PATH"

# Step 3: Install packages
echo "[3/6] Installing packages..."
opkg update
opkg install -d usb mosquitto-client-ssl
opkg install -d usb adb

# Step 4: Create bridge directory
echo "[4/6] Setting up bridge files..."
mkdir -p "${INSTALL_DIR}/certs"
mkdir -p "${INSTALL_DIR}/devices"

# Copy bridge files (assumes they're in the same dir as this script)
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cp "${SCRIPT_DIR}/bridge.sh" "${INSTALL_DIR}/"
cp "${SCRIPT_DIR}/bridge.conf" "${INSTALL_DIR}/"
cp "${SCRIPT_DIR}/devices/android_tv.sh" "${INSTALL_DIR}/devices/"
chmod +x "${INSTALL_DIR}/bridge.sh"

echo "  Bridge installed to ${INSTALL_DIR}"

# Step 5: Set up auto-start via init.d
echo "[5/6] Configuring auto-start..."
cat > /etc/init.d/alexa-bridge << 'INITEOF'
#!/bin/sh /etc/rc.common
# Alexa TV Bridge service

START=99
STOP=10

USE_PROCD=1

start_service() {
    procd_open_instance
    procd_set_param command /bin/sh /mnt/usb/alexa-bridge/bridge.sh
    procd_set_param respawn 3600 5 5
    procd_set_param stdout 1
    procd_set_param stderr 1
    procd_close_instance
}
INITEOF
chmod +x /etc/init.d/alexa-bridge
/etc/init.d/alexa-bridge enable

# Step 6: Remind about certs
echo "[6/6] Setup complete!"
echo ""
echo "=== Next steps ==="
echo "1. Copy AWS IoT certificates to: ${INSTALL_DIR}/certs/"
echo "   - AmazonRootCA1.pem (CA cert)"
echo "   - client.crt (thing certificate)"
echo "   - client.key (private key)"
echo ""
echo "2. Edit ${INSTALL_DIR}/bridge.conf with your AWS IoT endpoint"
echo ""
echo "3. Enable ADB on your TVs:"
echo "   Settings > About > Build Number (tap 7x) > Developer Options > ADB Debugging ON"
echo ""
echo "4. Connect to TVs: adb connect 192.168.8.100:5555"
echo ""
echo "5. Start the bridge: /etc/init.d/alexa-bridge start"
