#!/bin/bash
# sudo bash setup.sh 1|2|lock|unlock
set -e
[ "$EUID" -eq 0 ] && [ -n "$SUDO_USER" ] || { echo "run with sudo"; exit 1; }
DIR=$(dirname "$(realpath "$0")")

case "$1" in
    lock)   raspi-config nonint enable_bootro
            raspi-config nonint do_overlayfs 0
            echo "Locked, now reboot."; exit ;;
    unlock) raspi-config nonint do_overlayfs 1
            echo "Unlocked, now reboot."; exit ;;
    1|2)    ;;
    *)      echo "usage: sudo bash setup.sh 1|2|lock|unlock"; exit 1 ;;
esac

[ "$(findmnt -n -o FSTYPE /)" != overlay ] || { echo "run 'setup.sh unlock' and reboot first"; exit 1; }
raspi-config nonint disable_bootro
mountpoint -q /boot/firmware && mount -o remount,rw /boot/firmware

apt-get update
apt-get install -y puredata-core python3-rpi.gpio python3-serial python3-smbus2 \
    alsa-utils i2c-tools overlayroot curl

# HiFiBerry as the only sound card
CFG=/boot/firmware/config.txt
sed -i 's/^dtparam=audio=on/dtparam=audio=off/; s/^dtoverlay=vc4-kms-v3d$/dtoverlay=vc4-kms-v3d,noaudio/' $CFG
grep -q '^dtoverlay=hifiberry-adc' $CFG || printf '\n[all]\ndtoverlay=hifiberry-adc\n' >> $CFG

raspi-config nonint do_i2c 0
raspi-config nonint do_serial_cons 1   # 1 = no login shell on serial
raspi-config nonint do_serial_hw 0     # 0 = serial port on

echo "$1" > /etc/mic2led-role
usermod -aG audio,gpio,i2c,dialout "$SUDO_USER"
chmod +x "$DIR/start_audio.sh"
for s in mic2led.service mic2led-settings.service; do
    sed "s|/home/pi/repos/mic2led|$DIR|g; s/^User=pi/User=$SUDO_USER/" "$DIR/$s" > /etc/systemd/system/$s
done
systemctl daemon-reload
systemctl enable mic2led.service mic2led-settings.service

if [ -n "$TS_AUTHKEY" ]; then
    command -v tailscale >/dev/null || curl -fsSL https://tailscale.com/install.sh | sh
    tailscale up --auth-key="$TS_AUTHKEY"
fi

echo "Done (role $1). Now: sudo reboot"
