#!/usr/bin/env python3
"""Pi 2: UART from Pi 1 -> local Pure Data (UDP)."""
import re
import socket

import serial

PD = ("127.0.0.1", 3000)
VALID = re.compile(rb"^(enc [1-8] -?\d+|btn [1-8] [01]|sw [01]);\n$")

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
with serial.Serial("/dev/serial0", 115200) as uart:
    while True:
        line = uart.readline()
        if VALID.match(line):  # drop noise and half lines
            sock.sendto(line, PD)
