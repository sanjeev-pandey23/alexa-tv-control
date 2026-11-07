#!/bin/sh
# Created by Sanjeev Pandey
# Android TV ADB command executor.
# EXTENSIBILITY: Add new device scripts (e.g., lg_webos.sh) alongside this file.

# Execute an ADB command on an Android TV.
# Args: $1=device_ip:port $2=adb_command $3=adb_args
execute_adb_command() {
    local device="$1"
    local cmd="$2"
    local args="$3"

    # Ensure device is connected
    adb connect "$device" 2>/dev/null

    case "$cmd" in
        keyevent)
            adb -s "$device" shell input keyevent "$args"
            ;;
        launch)
            # args = component name (e.g., com.netflix.ninja/.MainActivity)
            adb -s "$device" shell am start -n "$args"
            ;;
        intent)
            # args = full am command (e.g., am broadcast ...)
            adb -s "$device" shell "$args"
            ;;
        set_volume)
            # Approximate: mute first, then send volume_up N times
            # args = target volume (0-100), we map to key presses (0-15 range typical)
            local target=$((args / 7))  # rough mapping: 100/15 ~ 7
            adb -s "$device" shell input keyevent KEYCODE_MUTE
            sleep 0.2
            adb -s "$device" shell input keyevent KEYCODE_MUTE
            local i=0
            while [ "$i" -lt "$target" ]; do
                adb -s "$device" shell input keyevent KEYCODE_VOLUME_UP
                sleep 0.1
                i=$((i + 1))
            done
            ;;
        *)
            logger -t "bridge" "Unknown ADB command: $cmd"
            ;;
    esac
}
