#mic2led
reads input signal from hifiberry ADC and sends corresponding PWM signal on pins 12 and 13

##setup
on raspi: (mic2led1 and mic2led2, user pi, pw standard luca pi pw)

`sudo raspi-config`

enable vnc

`sudo nano /boot/firmware/config.txt`

add `dtoverlay=hifiberry-adc`

`sudo reboot`

mit `arecord -l` checken ob ADC erkannt und welchen index die soundcard hat. `amixer scontrols -c 1` zeigt verfügbare commands an

`amixer sset "ADC Left Input" "{VIN1P, VIN1M}[DIFF]" -c 1`

`amixer sset "ADC Right Input" "{VIN2P, VIN2M}[DIFF]" -c 1`

`amixer sset ADC 40db -c 1`

`sudo alsactl store`

`curl -fsSL https://tailscale.com/install.sh | sh`

`sudo tailscale up --auth-key=KEY`

`sudo apt install puredata`

`mkdir repos`

`cd repos`

`git clone https://github.com/mak-simgithub/mic2led.git`

`cd mic2led/`

`sudo apt install python3-rpi.gpio`

`sudo cp mic2led.service /etc/systemd/system/mic2led.service`

`sudo chmod +x /home/pi/repos/mic2led/start_audio.sh`

`sudo systemctl daemon-reload`

`sudo systemctl enable mic2led.service`

`sudo systemctl start mic2led.service`

`sudo raspi-config`

Performance Options → Overlay File System → Enable

##debug
`alsamixer` to see settings

`sudo systemctl start mic2led.service` to see output of service

##config Töbe master from left to right

- 1: mic2led1 -> ADC Left -> 1, 12dB -> direct mic
- 2: mic2led1 -> ADC Right -> 2, broken
- 3: mic2led2 -> ADC Left -> 1, 0dB -> Aux?
- 4: mic2led2 -> ADC Right -> 2 , 0dB -> Aux?



