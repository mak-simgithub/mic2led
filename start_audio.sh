#!/bin/bash

# Wait for the HiFiBerry and find its card number
CARD=""
until [ -n "$CARD" ]; do
    sleep 0.2
    CARD=$(arecord -l 2>/dev/null | awk '/hifiberry/ {sub(":","",$2); print $2; exit}')
done

# Force ADC init
amixer -c "$CARD" sset ADC 5db
sleep 0.2

cd /home/pi/repos/mic2led
/usr/bin/python3 udp2gpio.py &
/usr/bin/pd -nogui -nodac basic.pd &

# If either one dies, exit so systemd restarts both
wait -n
exit 1
