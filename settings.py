#!/usr/bin/env python3
"""mic2led2 reads the 8Encoder and shares changes, mic2led1 receives them."""
import re, socket, struct, threading, time
import serial

PD = ("127.0.0.1", 3000)
ADDR = 0x41
STEP = 2  # percent per encoder count, change to taste

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


beat = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # heartbeat from udp2gpio.py
beat.bind(("127.0.0.1", 5001))


def report_ready(uart):
    while True:
        beat.recv(16)
        uart.write(b"ready\n")  # to mic2led2


def receiver(uart):
    threading.Thread(target=report_ready, args=(uart,), daemon=True).start()
    valid = re.compile(rb"(sens|max) [12] -?\d+\.\d+;\n$")
    while True:
        m = valid.search(uart.readline())
        if m:
            sock.sendto(m.group(0), PD)


def set_led(bus, i, value, ready):
    x = value / 100
    if not ready:
        rgb = [40, 0, 0]
    elif i % 2 == 0:  # sensitivity: red -> green
        rgb = [int(40 * (1 - x)), int(40 * x), 0]
    else:  # max brightness: dark -> bright white (squared looks more even)
        rgb = [int(100 * x * x)] * 3
    bus.write_i2c_block_data(ADDR, 0x70 + i * 3, rgb)


def read_counter(bus, i):
    from smbus2 import i2c_msg
    bus.i2c_rdwr(i2c_msg.write(ADDR, [i * 4]))
    msg = i2c_msg.read(ADDR, 4)
    bus.i2c_rdwr(msg)
    return struct.unpack("<i", bytes(msg))[0]


def send(uart, i, value):
    ch = i // 2  # encoders come in pairs: sensitivity, max brightness
    n = ch % 2 + 1  # local Pd channel
    if i % 2 == 0:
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
    values = [50, 100] * 4  # (sensitivity, max brightness) for ch1-4
    prev = [None] * 8
    leds_stale = set(range(8))
    ready = False
    local_seen = remote_seen = float("-inf")
    buf = b""
    beat.setblocking(False)
    while True:
        now = time.monotonic()
        try:
            while True:
                beat.recv(16)
                local_seen = now
        except BlockingIOError:
            pass
        buf += uart.read(uart.in_waiting)
        if b"ready\n" in buf:
            remote_seen = now
            buf = b""
        buf = buf[-5:]

        is_ready = now - local_seen < 2 and now - remote_seen < 2
        if is_ready != ready:
            ready = is_ready
            leds_stale = set(range(8))
            if ready:  # once, so the colors match what is applied
                for i in range(8):
                    send(uart, i, values[i])
        try:
            for i in range(8):
                count = read_counter(bus, i)
                delta = 0 if prev[i] is None else count - prev[i]
                prev[i] = count
                if ready and delta and abs(delta) < 50:  # ignore glitches
                    new = max(0, min(100, values[i] + delta * STEP))
                    if new != values[i]:
                        values[i] = new
                        leds_stale.add(i)
                        send(uart, i, new)
            for i in list(leds_stale):
                set_led(bus, i, values[i], ready)
                leds_stale.discard(i)
        except OSError:
            leds_stale = set(range(8))
            time.sleep(0.2)
        time.sleep(0.02)


with serial.Serial("/dev/serial0", 115200) as port:
    with open("/etc/mic2led-role") as f:  # written by setup.sh
        role = f.read().strip()
    (knobs if role == "2" else receiver)(port)
