#!/bin/bash
ADC_GAIN=5db
cd "$(dirname "$0")"

# Ctrl+C / stop: also stop udp2gpio and Pd (background jobs ignore Ctrl+C)
trap 'kill $(jobs -p) 2>/dev/null' EXIT
trap 'exit 130' INT TERM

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

# Ask Pd for its own number of the HiFiBerry input (the "plug-in" variant)
# override for testing: PD_IN=1 ./start_audio.sh ...
if [ -z "$PD_IN" ]; then
    PD_IN=$(timeout 10 /usr/bin/pd -nogui -noprefs -alsa -listdev 2>&1 | awk '
        /audio input devices/  { sec = 1; next }
        /audio output devices/ { sec = 0 }
        sec && tolower($0) ~ /hifiberry/ && /plug-in/ { print int($1); exit }')
fi
[ -n "$PD_IN" ] || { echo "HiFiBerry not in Pd's device list:"; /usr/bin/pd -nogui -noprefs -alsa -listdev 2>&1; exit 1; }
echo "HiFiBerry is card $CARD, Pd input device $PD_IN"
/usr/bin/pd -nogui -noprefs -alsa -nodac -audioindev "$PD_IN" \
    -inchannels 2 -r 48000 -audiobuf 25 "$@" basic.pd &

# If either one dies, exit so systemd restarts both
wait -n
exit 1
