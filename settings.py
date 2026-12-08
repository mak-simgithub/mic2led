#!/usr/bin/env python3
"""mic2led2 reads the 8Encoder and shares changes, mic2led1 receives them."""
import colorsys, re, socket, struct, time
import serial

PD = ("127.0.0.1", 3000)
ADDR = 0x41
STEP = 2  # percent per encoder count, change to taste

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


def receiver(uart):
    valid = re.compile(rb"(sens|max) [12] -?\d+\.\d+;\n$")
    while True:
        m = valid.search(uart.readline())
        if m:
            sock.sendto(m.group(0), PD)


def set_led(bus, i, value):
    # 0 % blue -> 50 % green -> 100 % red
    rgb = colorsys.hsv_to_rgb((1 - value / 100) * 2 / 3, 1, 40)  # 40 = LED brightness
    bus.write_i2c_block_data(ADDR, 0x70 + i * 3, [int(c) for c in rgb])


def read_counter(bus, i):
    from smbus2 import i2c_msg
    bus.i2c_rdwr(i2c_msg.write(ADDR, [i * 4]))
    msg = i2c_msg.read(ADDR, 4)
    bus.i2c_rdwr(msg)
    return struct.unpack("<i", bytes(msg))[0]


def send(uart, i, value):
    ch = i % 4
    n = ch % 2 + 1  # local Pd channel
    if i < 4:
        line = f"sens {n} {(value - 50) * 0.6:.3f};\n"  # -30 .. +30 dB
    else:
        line = f"max {n} {value / 100:.3f};\n"
    if ch < 2:
        uart.write(line.encode())  # to mic2led1
    else:
        sock.sendto(line.encode(), PD)


def knobs(uart):
    from smbus2 import SMBus
    bus = SMBus(1)
    values = [50] * 4 + [100] * 4  # sensitivity ch1-4, max brightness ch1-4
    prev = [None] * 8
    leds_stale = set(range(8))
    while True:
        try:
            for i in range(8):
                count = read_counter(bus, i)
                delta = 0 if prev[i] is None else count - prev[i]
                prev[i] = count
                if delta and abs(delta) < 50:  # ignore glitches
                    new = max(0, min(100, values[i] + delta * STEP))
                    if new != values[i]:
                        values[i] = new
                        leds_stale.add(i)
                        send(uart, i, new)
            for i in list(leds_stale):
                set_led(bus, i, values[i])
                leds_stale.discard(i)
        except OSError:
            leds_stale = set(range(8))
            time.sleep(0.2)
        time.sleep(0.02)


with serial.Serial("/dev/serial0", 115200) as port:
    with open("/etc/mic2led-role") as f:  # written by setup.sh
        role = f.read().strip()
    (knobs if role == "2" else receiver)(port)
