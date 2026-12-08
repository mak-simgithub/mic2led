# mic2led
reads input signal from hifiberry ADC and sends corresponding PWM signal on pins 12 and 13.
An M5Stack 8Encoder on mic2led2 sets sensitivity and max brightness per channel.

## wiring
8Encoder -> mic2led2: black pin 6 (GND), red pin 2 (5V), yellow pin 3 (SDA), white pin 5 (SCL)

mic2led2 pin 8 (TX) -> mic2led1 pin 10 (RX), and GND pin 14 -> pin 14

## setup (both Pis)
Flash Raspberry Pi OS Lite with Imager: hostname mic2led1 / mic2led2 (the hostname decides the role), user pi, SSH on.
Set hostname with `sudo hostnamectl set-hostname new-hostname`
Connect to wifi with `sudo nmtui`, then activate radio also in software

```
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up --auth-key=KEY
sudo apt install git
```

then run setup script or manually do:

`sudo nano /boot/firmware/config.txt`
- add `dtoverlay=hifiberry-adc`
- set `dtparam=audio=off`
- change `dtoverlay=vc4-kms-v3d` to `dtoverlay=vc4-kms-v3d,noaudio`

```
sudo raspi-config nonint do_i2c 0
sudo raspi-config nonint do_serial_cons 1
sudo raspi-config nonint do_serial_hw 0
sudo reboot
```

check the card with `arecord -l`, then (X = card number)

```
amixer sset "ADC Left Input" "{VIN1P, VIN1M}[DIFF]" -c X
amixer sset "ADC Right Input" "{VIN2P, VIN2M}[DIFF]" -c X
sudo alsactl store

sudo apt install puredata python3-rpi.gpio python3-serial python3-smbus2 i2c-tools
mkdir repos && cd repos
git clone https://github.com/mak-simgithub/mic2led.git
cd mic2led
chmod +x start_audio.sh
sudo cp mic2led.service mic2led-settings.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now mic2led mic2led-settings
```

Test everything, then `sudo raspi-config` -> Performance Options -> Overlay File System -> enable, write-protect boot partition: yes.

To change anything later, disable the overlay and reboot first.

## knobs
- encoders 1-4: sensitivity channel 1-4 (blue LED), -30 to +30 dB, middle = 0 dB
- encoders 5-8: max brightness channel 1-4 (orange LED)

Nothing is saved: after power-up all channels are at 0 dB and 100% max. Changes are sent only when a knob turns, so if one Pi restarts on its own, turn the knob to update it.

## calibration
No auto-ranging: at 0 dB a level of 40 is dark and 70 is full (Pd dB, 100 = full scale). To see the levels:

```
sudo systemctl stop mic2led
cd ~/repos/mic2led
pd -nogui -nodac -stderr -send "debug 1" basic.pd
```

Note the level when quiet and when loud, then adjust `40` (dark level) and `30` (dark to full) in both expr objects in basic.pd. Restart with `sudo systemctl start mic2led`.

## debug
`journalctl -u mic2led -u mic2led-settings -f`

`i2cdetect -y 1` on mic2led2 should show 41

## config from left to right

- 1: mic2led1 -> ADC Left -> 1
- 2: mic2led1 -> ADC Right -> 2
- 3: mic2led2 -> ADC Left -> 1
- 4: mic2led2 -> ADC Right -> 2
