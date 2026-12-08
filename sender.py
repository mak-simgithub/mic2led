#!/usr/bin/env python3
"""Pi 1: 8Encoder (I2C) -> local Pure Data (UDP) and Pi 2 (UART)."""
import socket
import struct
import time

import serial
from smbus2 import SMBus, i2c_msg

ADDR = 0x41
REG_COUNTER, REG_RESET, REG_BUTTON, REG_SWITCH = 0x00, 0x40, 0x50, 0x60
PD = ("127.0.0.1", 3000)


def read(bus, reg, length):
    # Two separate transactions, like M5Stack's own library does
    bus.i2c_rdwr(i2c_msg.write(ADDR, [reg]))
    msg = i2c_msg.read(ADDR, length)
    bus.i2c_rdwr(msg)
    return bytes(msg)


def read_all(bus):
    state = {}
    for i in range(8):
        state[f"enc {i+1}"] = struct.unpack("<i", read(bus, REG_COUNTER + i * 4, 4))[0]
        state[f"btn {i+1}"] = 0 if read(bus, REG_BUTTON + i, 1)[0] else 1  # 1 = pressed
    state["sw"] = read(bus, REG_SWITCH, 1)[0]
    return state


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    uart = serial.Serial("/dev/serial0", 115200, timeout=0)
    last = {}
    with SMBus(1) as bus:
        for i in range(8):
            bus.write_byte_data(ADDR, REG_RESET + i, 1)  # start at zero
        while True:
            try:
                state = read_all(bus)
            except OSError as e:
                print("I2C error:", e)
                time.sleep(0.5)
                continue
            for key, value in state.items():
                if last.get(key) != value:
                    line = f"{key} {value};\n".encode()
                    sock.sendto(line, PD)
                    uart.write(line)
            last = state
            time.sleep(0.01)


if __name__ == "__main__":
    main()
