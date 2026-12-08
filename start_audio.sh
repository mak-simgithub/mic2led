#!/bin/bash
ADC_GAIN=5db
cd "$(dirname "$0")"

# Wait for the HiFiBerry and find its card number
CARD=""
until [ -n "$CARD" ]; do
    sleep 0.2
    CARD=$(arecord -l 2>/dev/null | awk '/hifiberry/ {sub(":","",$2); print $2; exit}')
done

amixer -q -c "$CARD" sset "ADC Left Input" "{VIN1P, VIN1M}[DIFF]"
amixer -q -c "$CARD" sset "ADC Right Input" "{VIN2P, VIN2M}[DIFF]"
amixer -q -c "$CARD" sset ADC "$ADC_GAIN"
sleep 0.2

/usr/bin/python3 udp2gpio.py &

# Pd lists two devices per card: (hardware), then (plug-in)
/usr/bin/pd -nogui -noprefs -alsa -nodac -audioindev $((2 * CARD + 2)) \
    -inchannels 2 -r 48000 -audiobuf 25 "$@" basic.pd &

# If either one dies, exit so systemd restarts both
wait -n
exit 1
